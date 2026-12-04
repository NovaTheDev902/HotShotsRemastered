// @category HotShots

/**
 * List every write to one address, with the containing function and, where the
 * written value is a resolvable literal, that value. Usage: -scriptArgs <addressHex>.
 * Prints one CSV line per writer: WriterAddress,ContainingFunction,WrittenValue
 * (WrittenValue blank when the source register isn't `zero` and no immediately
 * preceding `li`/`addiu <reg>,zero,<imm>` sets it — i.e. a computed value).
 *
 * NOTE: this script has not been run in a live Ghidra session (no .gpr project
 * survives for this project's overlays). `native/mode-select-writers.csv` was
 * produced by reading the already-decompiled C and disassembly text by hand,
 * not by this script — see the M0 plan's ledger for that ruling. Treat this
 * file as a reusable tool for the next person who does have a live session,
 * not as the source of the existing CSV.
 */
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.lang.Register;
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
            println(from + "," + ownerText + "," + resolveStoredValue(from));
        }
    }

    /**
     * For a store instruction at `from`, return the literal value being stored
     * as a string, or "" if it isn't statically resolvable. Operand 0 of a
     * MIPS store (sw/sh/sb) is the source register, never the memory operand
     * that holds the address displacement — only that operand's register
     * matters here, not any Scalar found elsewhere in the instruction.
     *
     * Limitation (documented, not fixed, since this can't be run to verify a
     * fix): the backward scan is a simple linear walk bounded to the
     * containing function, with no control-flow analysis. If the store is
     * reachable from more than one path that sets its source register to
     * different values, this reports whichever set it last in program order
     * on the path this scan happens to walk — not necessarily the only value
     * that can reach this store. Confirm with a real Ghidra run before
     * trusting a non-zero, non-blank result for a register other than `zero`.
     */
    private String resolveStoredValue(Address from) {
        Instruction instruction = currentProgram.getListing().getInstructionAt(from);
        if (instruction == null || instruction.getNumOperands() == 0) return "";
        Register sourceRegister = instruction.getRegister(0);
        if (sourceRegister == null) return "";
        if ("zero".equals(sourceRegister.getName())) return "0";

        Function owner = getFunctionContaining(from);
        Instruction cursor = instruction.getPrevious();
        while (cursor != null && owner != null && owner.getBody().contains(cursor.getAddress())) {
            Register destRegister = cursor.getNumOperands() > 0 ? cursor.getRegister(0) : null;
            if (destRegister != null && destRegister.getName().equals(sourceRegister.getName())) {
                for (int i = 1; i < cursor.getNumOperands(); i++) {
                    for (Object object : cursor.getOpObjects(i)) {
                        if (object instanceof Scalar) return Long.toString(((Scalar) object).getValue());
                    }
                }
                return ""; // reassigned from something other than a literal
            }
            cursor = cursor.getPrevious();
        }
        return "";
    }
}
