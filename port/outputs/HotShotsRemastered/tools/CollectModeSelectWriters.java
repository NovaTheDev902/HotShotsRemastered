// @category HotShots

/**
 * List every write to one address, with the containing function and, where the
 * written value is a resolvable literal, that value. Usage: -scriptArgs <addressHex>.
 * Prints one CSV line per writer: WriterAddress,ContainingFunction,WrittenValue
 * (WrittenValue blank when it isn't a static literal Ghidra's analysis resolved).
 */
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.scalar.Scalar;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

public class CollectModeSelectWriters extends GhidraScript {
    @Override
    public void run() throws Exception {
        Address target = toAddr(Long.decode(getScriptArgs()[0]));
        ReferenceIterator refs = currentProgram.getReferenceManager().getReferencesTo(target);
        while (refs.hasNext() && !monitor.isCancelled()) {
            Reference ref = refs.next();
            if (!ref.getReferenceType().isWrite()) continue;
            Address from = ref.getFromAddress();
            Function owner = getFunctionContaining(from);
            String ownerText = owner != null ? owner.getEntryPoint().toString() : "none";
            String value = "";
            Instruction instruction = currentProgram.getListing().getInstructionAt(from);
            if (instruction != null) {
                for (int i = 0; i < instruction.getNumOperands(); i++) {
                    Object[] objects = instruction.getOpObjects(i);
                    for (Object object : objects) {
                        if (object instanceof Scalar) {
                            value = Long.toString(((Scalar) object).getValue());
                        }
                    }
                }
            }
            println(from + "," + ownerText + "," + value);
        }
    }
}
