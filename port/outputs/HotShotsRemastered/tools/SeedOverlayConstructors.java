// Discover routines referenced by the original MWo3 constructor table.
// @category HotShots
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;

public class SeedOverlayConstructors extends GhidraScript {
    public void run() throws Exception {
        var header = currentProgram.getMemory().getBlock(".overlay.header");
        if (header == null) throw new IllegalStateException("Missing MWo3 header");
        long first = Integer.toUnsignedLong(getInt(header.getStart().add(24)));
        long end = Integer.toUnsignedLong(getInt(header.getStart().add(28)));
        int count=0;
        for (long cursor=first; cursor<end; cursor+=4) {
            long pc=Integer.toUnsignedLong(getInt(toAddr(cursor)));
            var address=toAddr(pc);
            if ((pc&3)!=0 || !currentProgram.getMemory().contains(address))
                throw new IllegalStateException("Invalid constructor target");
            currentProgram.getSymbolTable().addExternalEntryPoint(address);
            createLabel(address,String.format("overlay_ctor_%08X",pc),true,SourceType.USER_DEFINED);
            disassemble(address);
            if (currentProgram.getFunctionManager().getFunctionAt(address)==null)
                createFunction(address,null);
            ++count;
        }
        println("Seeded overlay constructor entries: "+count);
    }
}
