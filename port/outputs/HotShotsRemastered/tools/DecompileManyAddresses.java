// @category HotShots
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import java.nio.file.Files;
import java.nio.file.Path;

public class DecompileManyAddresses extends GhidraScript {
    @Override
    public void run() throws Exception {
        Path output = Path.of(getScriptArgs()[0]);
        Files.createDirectories(output);
        StringBuilder functionMap = new StringBuilder("Name,Start,End,Size\n");
        DecompInterface decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);
        for (int i = 1; i < getScriptArgs().length; i++) {
            long raw = Long.decode(getScriptArgs()[i]);
            var entry = toAddr(raw);
            Function function = currentProgram.getFunctionManager().getFunctionAt(entry);
            if (function == null) {
                disassemble(entry);
                function = createFunction(entry, null);
            }
            if (function == null) {
                println("No function could be created at " + entry);
                continue;
            }
            var result = decompiler.decompileFunction(function, 60, monitor);
            StringBuilder text = new StringBuilder("// ").append(function.getName())
                .append(" at ").append(function.getEntryPoint()).append("\n");
            var instructions = currentProgram.getListing().getInstructions(function.getBody(), true);
            while (instructions.hasNext()) text.append(instructions.next()).append('\n');
            text.append("\n").append(result.decompileCompleted()
                ? result.getDecompiledFunction().getC() : "// " + result.getErrorMessage());
            Path file = output.resolve(String.format("FUN_%08x.c", raw));
            Files.writeString(file, text.toString());
            long start = function.getEntryPoint().getOffset();
            long end = function.getBody().getMaxAddress().getOffset() + 1;
            functionMap.append(String.format("%s,0x%08X,0x%08X,%d%n",
                function.getName(), start, end, end - start));
            println("Wrote " + file + " for " + function.getEntryPoint() +
                " range [0x" + Long.toHexString(start) + ",0x" + Long.toHexString(end) + ")");
        }
        Files.writeString(output.resolve("function-map.csv"), functionMap.toString());
        decompiler.dispose();
    }
}
