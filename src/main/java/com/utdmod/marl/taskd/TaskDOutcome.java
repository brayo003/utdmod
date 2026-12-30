package com.utdmod.marl.taskd;

/** Pure Task D reward and collective-outcome calculation (preserved corrected semantics). */
public final class TaskDOutcome {
    public record ActionScore(int requestedAction, int effectiveAction, boolean actionValid,
                              String actionName, double reward, boolean success) {}

    private TaskDOutcome() {}

    public static ActionScore score(int requestedAction, int hiddenBit,
                                    TaskDRole activeRole) {
        String[] names = activeRole.actionNames();
        boolean valid = requestedAction >= 0 && requestedAction < names.length;
        int effective = valid ? requestedAction : 0;
        int guess = effective == 0 ? -1 : effective - 1;
        boolean success = guess == hiddenBit;
        double reward = !valid ? -1.0 : effective == 0 ? -0.2 : success ? 1.0 : -1.0;
        return new ActionScore(requestedAction, effective, valid, names[effective], reward, success);
    }

    public static double collective(double a1Reward, boolean a1Success,
                                    double a2Reward, boolean a2Success) {
        return a1Reward + a2Reward + (a1Success && a2Success ? 0.5 : 0.0);
    }
}
