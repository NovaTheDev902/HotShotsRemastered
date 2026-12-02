// Pre-load script for raw overlay .BIN files.
// @category HotShots
// Usage: -preScript LoadRawBin.java <loadAddressHex>
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;
import java.io.*;
import java.nio.file.*;
import java.util.*;

public class LoadRawBin extends GhidraScript {
    public void run() throws Exception {
        if (getScriptArgs().length < 1) {
            println("Usage: LoadRawBin.java <loadAddressHex>");
            return;
        }
        long loadAddr = Long.decode(getScriptArgs()[0]);
        // The import path is available via currentProgram or we read from a known location
        // This script runs during import; the file is being loaded raw
        Memory mem = currentProgram.getMemory();
        // Create a block at the load address - size will be set by the loader
        // We just need to ensure the address space is mapped
        try {
            Address start = toAddr(loadAddr);
            MemoryBlock block = mem.createInitializedBlock("overlay",
                start, (int)currentProgram.getMemory().getMaxAddress().getOffset() - loadAddr + 1,
                (byte)0, monitor);
            println("Created overlay block at 0x" + Long.toHexString(loadAddr));
        } catch (Exception e) {
            println("Block may already exist: " + e.getMessage());
        }
    }
}
