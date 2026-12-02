// Export discovered functions, disassembly and targeted overlay-loader decompilation.
// @category HotShots
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import java.io.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

public class InspectHotShots extends GhidraScript {
    public void run() throws Exception {
        Path out = Path.of(getScriptArgs()[0]);
        boolean perProgram = getScriptArgs().length > 1 && getScriptArgs()[1].equals("per-program");
        if (perProgram) out = out.resolve(currentProgram.getName());
        Files.createDirectories(out);
        var listing = currentProgram.getListing();
        var fm = currentProgram.getFunctionManager();
        try (PrintWriter csv = new PrintWriter(out.resolve("functions.csv").toFile());
             PrintWriter asm = new PrintWriter(out.resolve("disassembly.txt").toFile())) {
            csv.println("Name,Start,End,Size,Ranges");
            for (var it = fm.getFunctions(true); it.hasNext();) {
                Function f = it.next();
                List<long[]> ranges = new ArrayList<>();
                for (var ins = listing.getInstructions(f.getBody(), true); ins.hasNext();) {
                    var instruction = ins.next();
                    long start = instruction.getAddress().getOffset(), end = start + instruction.getLength();
                    if (!ranges.isEmpty() && ranges.get(ranges.size()-1)[1] == start)
                        ranges.get(ranges.size()-1)[1] = end;
                    else ranges.add(new long[]{start,end});
                }
                if (ranges.isEmpty() || ranges.get(0)[0] != f.getEntryPoint().getOffset()) continue;
                List<String> fields = new ArrayList<>();
                long size = 0;
                for (long[] range : ranges) {
                    fields.add(String.format("0x%08X-0x%08X",range[0],range[1]));
                    size += range[1]-range[0];
                }
                csv.printf("%s,0x%08X,0x%08X,%d,%s%n", f.getName(),
                    f.getEntryPoint().getOffset(), ranges.get(ranges.size()-1)[1], size,
                    String.join("|",fields));
                asm.println("\n// " + f.getName() + " " + f.getEntryPoint());
                for (var ins = listing.getInstructions(f.getBody(), true); ins.hasNext();) {
                    var i = ins.next();
                    asm.println(i.getAddress() + " " + i.toString());
                }
            }
        }
        Set<Function> selected = new LinkedHashSet<>();
        var overlayHeader = currentProgram.getMemory().getBlock(".overlay.header");
        if (overlayHeader != null) {
            Function entry = fm.getFunctionAt(overlayHeader.getStart().add(0x80));
            if (entry != null) selected.add(entry);
        }
        try (PrintWriter refs = new PrintWriter(out.resolve("overlay-references.txt").toFile())) {
            for (String needle : new String[]{"load overlay", "system.bin", "MWo3"}) {
                byte[] pattern = needle.getBytes(StandardCharsets.US_ASCII);
                Address cursor = currentProgram.getMinAddress();
                while (cursor != null) {
                    Address hit = currentProgram.getMemory().findBytes(cursor, pattern, null, true, monitor);
                    if (hit == null) break;
                    refs.println(needle + " at " + hit);
                    for (var it = currentProgram.getReferenceManager().getReferencesTo(hit); it.hasNext();) {
                        var r = it.next();
                        Function f = fm.getFunctionContaining(r.getFromAddress());
                        refs.println("  " + r + " function=" + (f==null ? "unknown" : f.getName()));
                        if (f != null) selected.add(f);
                    }
                    cursor = hit.next();
                }
            }
        }
        // Caller context is useful for determining when overlay registration must change.
        for (Function f : new ArrayList<>(selected)) selected.addAll(f.getCallingFunctions(monitor));
        if (getScriptArgs().length > 1 && !perProgram) {
            for (String address : getScriptArgs()[1].split(",")) {
                Function f = fm.getFunctionContaining(toAddr(Long.decode(address)));
                if (f != null) selected.add(f);
            }
        }
        var decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);
        try (PrintWriter writer = new PrintWriter(out.resolve("selected-decompiled.c").toFile())) {
            for (Function f : selected) {
                var result = decompiler.decompileFunction(f, 60, monitor);
                writer.println("\n// " + f.getName() + " at " + f.getEntryPoint());
                if (result.decompileCompleted()) writer.println(result.getDecompiledFunction().getC());
                else writer.println("// " + result.getErrorMessage());
            }
        } finally { decompiler.dispose(); }
        println("Exported " + fm.getFunctionCount() + " functions and " + selected.size() + " decompilations");
    }
}
