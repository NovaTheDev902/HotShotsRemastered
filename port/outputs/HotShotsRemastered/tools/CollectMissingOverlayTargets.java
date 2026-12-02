// @category HotShots
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.AddressSet;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashSet;
import java.util.TreeSet;

/** Audit decoded original direct control flow against one overlay's dispatcher. */
public class CollectMissingOverlayTargets extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        HashSet<Long> registered = new HashSet<>();
        for (String line : Files.readAllLines(Path.of(args[0])))
            if (!line.isBlank()) registered.add(Long.decode(line.trim()));
        long begin = Long.decode(args[1]), end = Long.decode(args[2]);
        TreeSet<Long> missing = new TreeSet<>();
        var instructions = currentProgram.getListing().getInstructions(
            new AddressSet(toAddr(begin), toAddr(end - 1)), true);
        while (instructions.hasNext() && !monitor.isCancelled()) {
            var instruction = instructions.next();
            // A conditional branch or fallthrough can leave a recovered body
            // through a shared tail. Those edges also need dispatcher coverage.
            int opcode = getInt(instruction.getAddress()) >>> 26;
            var owner = getFunctionContaining(instruction.getAddress());
            for (var address : instruction.getFlows()) {
                long target = address.getOffset();
                if (opcode != 2 && opcode != 3 &&
                    (owner == null || owner.getBody().contains(address))) continue;
                if (target >= begin && target < end && (target & 3) == 0 &&
                    !registered.contains(target)) missing.add(target);
            }
            var fallthrough = instruction.getFallThrough();
            if (owner != null && fallthrough != null && !instruction.isInDelaySlot() &&
                !owner.getBody().contains(fallthrough)) {
                long target = fallthrough.getOffset();
                if (target >= begin && target < end && (target & 3) == 0 &&
                    !registered.contains(target)) missing.add(target);
            }
        }
        StringBuilder output = new StringBuilder();
        for (long target : missing) output.append(String.format("0x%08X%n", target));
        Files.writeString(Path.of(args[3]), output.toString());
        println("Decoded original overlay flows: " + missing.size() + " unregistered targets");
    }
}
