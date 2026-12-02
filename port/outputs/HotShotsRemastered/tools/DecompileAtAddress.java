// @category HotShots
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import java.nio.file.Files;
import java.nio.file.Path;

public class DecompileAtAddress extends GhidraScript {
    @Override
    public void run() throws Exception {
        long raw = Long.decode(getScriptArgs()[0]);
        var entry = toAddr(raw);
        Function function = currentProgram.getFunctionManager().getFunctionAt(entry);
        if (function == null) {
            disassemble(entry);
            function = createFunction(entry, null);
        }
        if (function == null) {
            println("No function could be created at " + entry);
            return;
        }
        DecompInterface decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);
        var result = decompiler.decompileFunction(function, 60, monitor);
        Path output = Path.of(getScriptArgs()[1]);
        Files.createDirectories(output.getParent());
        StringBuilder text = new StringBuilder("// ").append(function.getName())
            .append(" at ").append(function.getEntryPoint()).append(" range=");
        var bodyRanges = function.getBody().getAddressRanges();
        boolean firstRange = true;
        long totalSize = 0;
        while (bodyRanges.hasNext()) {
            var range = bodyRanges.next();
            if (!firstRange) text.append('|');
            firstRange = false;
            text.append(String.format("0x%08X-0x%08X", range.getMinAddress().getOffset(),
                range.getMaxAddress().getOffset() + 1));
            totalSize += range.getMaxAddress().getOffset() - range.getMinAddress().getOffset() + 1;
        }
        text.append(" size=").append(totalSize).append("\n");
        var instructions = currentProgram.getListing().getInstructions(function.getBody(), true);
        while (instructions.hasNext()) text.append(instructions.next()).append('\n');
        text.append("\n").append(result.decompileCompleted()
            ? result.getDecompiledFunction().getC() : "// " + result.getErrorMessage());
        Files.writeString(output, text.toString());
        decompiler.dispose();
        println("Wrote " + output + " for " + function.getEntryPoint());
    }
}
