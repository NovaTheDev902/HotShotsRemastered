// Apply SDK signature names before analysis; names are hints, not proof of correctness.
// @category HotShots
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.nio.file.*;

public class SeedHotShots extends GhidraScript {
    public void run() throws Exception {
        for (String line : Files.readAllLines(Path.of(getScriptArgs()[0]))) {
            String[] fields = line.split(",", 2);
            if (fields.length != 2) continue;
            var address = toAddr(Long.decode(fields[0]));
            createLabel(address, fields[1], true, SourceType.USER_DEFINED);
            currentProgram.getSymbolTable().addExternalEntryPoint(address);
        }
    }
}
