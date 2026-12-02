// Recover callable routines referenced through overlay data/vtables.
// @category HotShots
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

public class SeedOverlayCodePointers extends GhidraScript {
    public void run() throws Exception {
        var memory=currentProgram.getMemory();
        var functions=currentProgram.getFunctionManager();
        Set<Long> visited=new HashSet<>();
        Set<Long> crossImageTargets=new TreeSet<>();
        int added=0;
        for (var block : memory.getBlocks()) {
            if (!block.getName().equals(".data")) continue;
            for (long location=block.getStart().getOffset();location+4<=block.getEnd().getOffset()+1;location+=4) {
                long pc=Integer.toUnsignedLong(getInt(toAddr(location)));
                if ((pc&3)!=0 || !visited.add(pc)) continue;
                var address=toAddr(pc);
                var target=memory.getBlock(address);
                if (target==null || !(target.getName().equals(".text") || target.getName().equals(".init"))) continue;
                if (functions.getFunctionContaining(address)!=null) continue;
                if (!disassemble(address)) continue;
                if (currentProgram.getListing().getInstructionAt(address)==null) continue;
                var function=createFunction(address,null);
                if (function!=null) {
                    currentProgram.getSymbolTable().addExternalEntryPoint(address);
                    println(String.format("Overlay code pointer at 0x%08X -> 0x%08X",location,pc));
                    ++added;
                }
            }
        }
        // Metrowerks also passes constructor/callback addresses as LUI plus
        // ADDIU/ORI constants. These never appear as full words in data tables.
        int immediateAdded=0;
        for (var iterator=currentProgram.getListing().getInstructions(true);iterator.hasNext();) {
            var instruction=iterator.next();
            var sourceBlock=memory.getBlock(instruction.getAddress());
            if (!(sourceBlock.getName().equals(".text") || sourceBlock.getName().equals(".init"))) continue;
            int word=getInt(instruction.getAddress());
            if ((word>>>26)!=15) continue;
            int register=(word>>>16)&31;
            var highRegister=instruction.getRegister(0);
            long upper=(word&0xFFFFL)<<16;
            var next=currentProgram.getListing().getInstructionAfter(instruction.getAddress());
            while (next!=null && next.getAddress().getOffset()<=instruction.getAddress().getOffset()+32) {
                int low=getInt(next.getAddress()),opcode=low>>>26;
                if ((opcode==9 || opcode==13) && ((low>>>21)&31)==register) {
                    long pc=(opcode==9 ? upper+(short)(low&0xFFFF) : upper|(low&0xFFFFL))&0xFFFFFFFFL;
                    var address=toAddr(pc);
                    var block=memory.getBlock(address);
                    if ((pc&3)==0 && block!=null && (block.getName().equals(".text") || block.getName().equals(".init")) && functions.getFunctionContaining(address)==null && visited.add(pc)) {
                        if (disassemble(address) && currentProgram.getListing().getInstructionAt(address)!=null && createFunction(address,null)!=null) {
                            currentProgram.getSymbolTable().addExternalEntryPoint(address);
                            println(String.format("Overlay immediate code pointer at %s -> 0x%08X",next.getAddress(),pc));
                            ++immediateAdded;
                        }
                    }
                }
                boolean written=false;
                for (Object result : next.getResultObjects()) if (result.equals(highRegister)) written=true;
                if (written || next.getFlowType().isCall() || next.getFlowType().isJump()) break;
                next=currentProgram.getListing().getInstructionAfter(next.getAddress());
            }
        }
        analyzeChanges(currentProgram);
        println("New data-referenced overlay functions: "+added);
        println("New immediate-referenced overlay functions: "+immediateAdded);
        int directAdded=0;
        for (var iterator=currentProgram.getListing().getInstructions(true);iterator.hasNext();) {
            var instruction=iterator.next();
            var sourceBlock=memory.getBlock(instruction.getAddress());
            if (sourceBlock==null || !(sourceBlock.getName().equals(".text") || sourceBlock.getName().equals(".init"))) continue;
            if (!instruction.getFlowType().isCall()) continue;
            for (var address : instruction.getFlows()) {
                var block=memory.getBlock(address);
                long pc=address.getOffset();
                if (block==null || !block.getName().equals(".boot")) continue;
                crossImageTargets.add(pc);
                if (functions.getFunctionContaining(address)==null && visited.add(pc) && disassemble(address) && currentProgram.getListing().getInstructionAt(address)!=null && createFunction(address,null)!=null) {
                    currentProgram.getSymbolTable().addExternalEntryPoint(address); ++directAdded;
                }
            }
        }
        analyzeChanges(currentProgram);
        println("New boot callback functions referenced by overlay code: "+directAdded);
        Path targets=Path.of(getScriptArgs()[0]);
        Files.createDirectories(targets.getParent());
        try (var writer=Files.newBufferedWriter(targets,StandardCharsets.UTF_8)) {
            for (long pc : crossImageTargets) writer.write(String.format("0x%08X%n",pc));
        }
        println("Recorded cross-image overlay call targets: "+crossImageTargets.size());
    }
}
