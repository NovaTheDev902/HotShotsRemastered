// Decompile ALL functions in the current program, one .c file per function.
// @category HotShots
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import java.io.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

public class DecompileAll extends GhidraScript {
    public void run() throws Exception {
        // Args: [0] = output directory
        Path outDir = Path.of(getScriptArgs()[0]);
        Path cDir = outDir.resolve("decompiled-all");
        Files.createDirectories(cDir);

        FunctionManager fm = currentProgram.getFunctionManager();
        DecompInterface decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);

        int total = 0, done = 0, failed = 0;
        try (PrintWriter index = new PrintWriter(
                new BufferedWriter(new OutputStreamWriter(
                        Files.newOutputStream(outDir.resolve("decompile-index.csv")),
                        StandardCharsets.UTF_8)))) {
            index.println("Address,Name,Size,Status,File");

            for (var it = fm.getFunctions(true); it.hasNext(); ) {
                Function f = it.next();
                total++;
                String safeName = f.getName()
                    .replaceAll("[^A-Za-z0-9_]", "_")
                    .replaceAll("^\\d", "_f_");
                String fileName = String.format("%s_%08X.c", safeName,
                    f.getEntryPoint().getOffset());
                Path cFile = cDir.resolve(fileName);

                try {
                    DecompileResults res = decompiler.decompileFunction(f, 120, monitor);
                    if (res.decompileCompleted()) {
                        String cCode = res.getDecompiledFunction().getC();
                        Files.writeString(cFile, cCode, StandardCharsets.UTF_8);
                        index.printf("0x%08X,%s,%d,OK,%s%n",
                            f.getEntryPoint().getOffset(), f.getName(),
                            f.getBody().getNumAddresses(), fileName);
                        done++;
                    } else {
                        Files.writeString(cFile,
                            "// DECOMPILATION FAILED: " + res.getErrorMessage() + "\n",
                            StandardCharsets.UTF_8);
                        index.printf("0x%08X,%s,%d,FAILED,%s%n",
                            f.getEntryPoint().getOffset(), f.getName(),
                            f.getBody().getNumAddresses(), fileName);
                        failed++;
                    }
                } catch (Exception e) {
                    Files.writeString(cFile,
                        "// EXCEPTION: " + e.getMessage() + "\n",
                        StandardCharsets.UTF_8);
                    index.printf("0x%08X,%s,%d,EXCEPTION,%s%n",
                        f.getEntryPoint().getOffset(), f.getName(),
                        f.getBody().getNumAddresses(), fileName);
                    failed++;
                }

                if (total % 50 == 0) {
                    println("Progress: " + total + " functions processed (" +
                        done + " done, " + failed + " failed)");
                }
                monitor.checkCanceled();
            }
        } finally {
            decompiler.dispose();
        }

        println("========================================");
        println("DecompileAll complete:");
        println("  Total functions: " + total);
        println("  Decompiled OK:   " + done);
        println("  Failed:          " + failed);
        println("  Output dir:      " + cDir);
        println("  Index:           " + outDir.resolve("decompile-index.csv"));
        println("========================================");
    }
}
