// @category HotShots
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import java.nio.file.Files;
import java.nio.file.Path;

/** Recover explicit cross-overlay call targets without inventing stubs. */
public class RecoverCallTargets extends GhidraScript {
    private record Fragment(String symbol, String row, String instructions) {}

    private int verifiedLeafSize(ghidra.program.model.address.Address entry) throws Exception {
        int first = getInt(entry);
        if (first == 0x03e00008) return 8; // jr ra and its original delay slot
        // Metrowerks virtual-base adjustment thunk: lw t9; addiu a0; j; addu a0,t9.
        if ((first & 0xffff0000) == 0x8c990000 &&
            (getInt(entry.add(4)) & 0xffff0000) == 0x24840000 &&
            (getInt(entry.add(8)) & 0xfc000000) == 0x08000000 &&
            getInt(entry.add(12)) == 0x00992021) return 16;
        return 0;
    }

    @Override
    public void run() throws Exception {
        Path input = Path.of(getScriptArgs()[0]);
        Path output = Path.of(getScriptArgs()[1]);
        String prefix = getScriptArgs().length > 2 ? getScriptArgs()[2] : "system_init_extra";
        Files.createDirectories(output);
        StringBuilder csv = new StringBuilder("Name,Start,End,Size,Ranges\n");
        StringBuilder report = new StringBuilder();
        int recovered = 0;
        var exportedFunctions = new java.util.HashSet<Long>();
        var fragments = new java.util.LinkedHashMap<Long, Fragment>();
        for (String line : Files.readAllLines(input)) {
            if (monitor.isCancelled()) break;
            String value = line.trim();
            if (value.isEmpty()) continue;
            var entry = toAddr(Long.decode(value));
            Function function = getFunctionAt(entry);
            Function containing = getFunctionContaining(entry);
            if (function == null && containing != null) {
                if (getScriptArgs().length > 3 && getScriptArgs()[3].equals("fragments")) {
                    // Shared tails can belong to an unrelated distant entry in
                    // Ghidra. Export the original contiguous code range rather
                    // than widening a function over the intervening routines.
                    var range = containing.getBody().getRangeContaining(entry);
                    long begin = range.getMinAddress().getOffset();
                    long end = range.getMaxAddress().getOffset() + 1;
                    if (exportedFunctions.contains(begin) || fragments.containsKey(begin)) {
                        report.append(value).append(" shares already exported fragment ")
                            .append(range).append('\n');
                        continue;
                    }
                    String symbol = prefix + String.format("_FUN_%08x", begin);
                    String row = String.format("%s,0x%08X,0x%08X,%d,0x%08X-0x%08X\n",
                        symbol, begin, end, end - begin, begin, end);
                    StringBuilder instructions = new StringBuilder();
                    var listing = currentProgram.getListing().getInstructions(
                        new ghidra.program.model.address.AddressSet(range.getMinAddress(), range.getMaxAddress()), true);
                    while (listing.hasNext()) {
                        var instruction = listing.next();
                        instructions.append(instruction.getAddress()).append(' ')
                            .append(instruction).append('\n');
                    }
                    fragments.put(begin, new Fragment(symbol, row, instructions.toString()));
                    report.append(value).append(" found shared code fragment ")
                        .append(range).append('\n');
                    continue;
                }
                report.append(value).append(" overlaps ")
                    .append(containing.getEntryPoint()).append('\n');
                continue;
            }
            if (getInstructionAt(entry) == null) {
                int size = verifiedLeafSize(entry);
                if (size != 0) {
                    clearListing(entry, entry.add(size - 1));
                    disassemble(entry);
                    report.append(value).append(" repaired verified ")
                        .append(size).append("-byte leaf\n");
                    function = getFunctionAt(entry);
                }
            }
            if (function == null) {
                disassemble(entry);
                function = createFunction(entry, null);
            }
            if (function == null || getInstructionAt(entry) == null) {
                report.append(value).append(" no instruction/function\n");
                continue;
            }
            if (!exportedFunctions.add(entry.getOffset())) {
                report.append(value).append(" duplicate target\n");
                continue;
            }
            var body = function.getBody();
            StringBuilder ranges = new StringBuilder();
            var iterator = body.getAddressRanges();
            long size = 0;
            long end = entry.getOffset();
            while (iterator.hasNext()) {
                var range = iterator.next();
                if (ranges.length() != 0) ranges.append('|');
                long limit = range.getMaxAddress().getOffset() + 1;
                ranges.append(String.format("0x%08X-0x%08X",
                    range.getMinAddress().getOffset(), limit));
                size += limit - range.getMinAddress().getOffset();
                end = Math.max(end, limit);
            }
            String symbol = prefix + String.format("_FUN_%08x", entry.getOffset());
            csv.append(String.format("%s,0x%08X,0x%08X,%d,%s\n",
                symbol, entry.getOffset(), end, size, ranges));
            StringBuilder instructions = new StringBuilder();
            var listing = currentProgram.getListing().getInstructions(body, true);
            while (listing.hasNext()) {
                var instruction = listing.next();
                instructions.append(instruction.getAddress()).append(' ')
                    .append(instruction).append('\n');
            }
            Files.writeString(output.resolve(symbol + ".asm"), instructions.toString());
            recovered++;
        }
        for (var entry : fragments.entrySet()) {
            if (exportedFunctions.contains(entry.getKey())) {
                report.append(String.format("0x%08X full function supersedes fragment\n", entry.getKey()));
                continue;
            }
            Fragment fragment = entry.getValue();
            csv.append(fragment.row());
            Files.writeString(output.resolve(fragment.symbol() + ".asm"), fragment.instructions());
            recovered++;
        }
        Files.writeString(output.resolve("functions.csv"), csv.toString());
        Files.writeString(output.resolve("recovery-report.txt"), report.toString());
        println("Recovered " + recovered + " call targets; report: " + output);
    }
}
