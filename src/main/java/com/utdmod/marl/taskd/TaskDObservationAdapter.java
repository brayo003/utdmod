package com.utdmod.marl.taskd;

import com.utdmod.marl.MinecraftObservation;
import com.utdmod.marl.MinecraftObservationAdapter;
import com.utdmod.marl.MinecraftObservationContract;
import com.utdmod.marl.ObservationContractException;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * Production Task D observation adapter. Reads only the authoritative published substrate
 * snapshot through {@link MinecraftObservationAdapter}, checks required chunk presence, and
 * builds the exact corrected 10-D contract:
 * [role_is_receiver, phase_norm, public_cue_a, public_noise,
 *  self_activation, self_memory, west_activation, west_memory, east_activation, east_memory].
 * Missing/unloaded chunks throw explicitly rather than becoming zero. No producer private
 * state or hidden answer is read.
 */
public final class TaskDObservationAdapter {
    @FunctionalInterface
    public interface ChunkLoadedCheck {
        boolean isLoaded(int chunkX, int chunkZ);
    }

    private static final int SELF_BLOCK = 0;
    private static final int WEST_BLOCK = 3;
    private static final int EAST_BLOCK = 4;

    private TaskDObservationAdapter() {}

    public static TaskDObservation sample(ChunkTensionData data, String receiverId,
                                          TaskDRole receiverRole, int chunkX, int chunkZ,
                                          double phaseNorm, double publicCueA, double publicNoise,
                                          long sampledServerTick) {
        return sample(data, receiverId, receiverRole, chunkX, chunkZ, phaseNorm, publicCueA,
            publicNoise, sampledServerTick, null);
    }

    public static TaskDObservation sample(ChunkTensionData data, String receiverId,
                                          TaskDRole receiverRole, int chunkX, int chunkZ,
                                          double phaseNorm, double publicCueA, double publicNoise,
                                          long sampledServerTick,
                                          ChunkLoadedCheck chunkLoadedCheck) {
        if (data == null) {
            throw new TaskDObservationUnavailableException(
                TaskDObservationUnavailableException.Reason.NULL_DATA, receiverId,
                "ChunkTensionData is null");
        }
        if (receiverRole == null || !receiverRole.isReceiver()) {
            throw new TaskDObservationUnavailableException(
                TaskDObservationUnavailableException.Reason.INVALID_CONTRACT, receiverId,
                "observation receiver role must be RELAY or DECIDER");
        }
        int[][] required = {{chunkX, chunkZ}, {chunkX - 1, chunkZ}, {chunkX + 1, chunkZ}};
        if (chunkLoadedCheck != null) {
            for (int[] r : required) {
                if (!chunkLoadedCheck.isLoaded(r[0], r[1])) {
                    throw new TaskDObservationUnavailableException(
                        TaskDObservationUnavailableException.Reason.UNLOADED_CHUNK, receiverId,
                        "required chunk not loaded: " + r[0] + "," + r[1]);
                }
            }
        }
        Map<ChunkPos, SubstrateState> published = data.getPublishedSubstrateView();
        List<String> missing = new ArrayList<>();
        for (int[] r : required) {
            if (!published.containsKey(new ChunkPos(r[0], r[1]))) {
                missing.add(r[0] + "," + r[1]);
            }
        }
        if (!missing.isEmpty()) {
            throw new TaskDObservationUnavailableException(
                TaskDObservationUnavailableException.Reason.MISSING_PUBLISHED_CHUNK, receiverId,
                "required published substrate chunks absent: " + missing);
        }
        double ex = chunkX * 16.0 + 8.0;
        double ez = chunkZ * 16.0 + 8.0;
        MinecraftObservation obs;
        try {
            obs = MinecraftObservationAdapter.sample(data, chunkX, chunkZ, ex, ez,
                sampledServerTick);
        } catch (ObservationContractException e) {
            throw new TaskDObservationUnavailableException(
                TaskDObservationUnavailableException.Reason.NON_FINITE_SUBSTRATE, receiverId,
                e.getMessage());
        }
        return fromMinecraftObservation(obs, receiverId, receiverRole,
            1.0, phaseNorm, publicCueA, publicNoise);
    }

    public static TaskDObservation fromMinecraftObservation(MinecraftObservation obs,
                                                            String receiverId,
                                                            TaskDRole receiverRole,
                                                            double roleIsReceiver,
                                                            double phaseNorm,
                                                            double publicCueA,
                                                            double publicNoise) {
        if (obs == null) {
            throw new TaskDObservationUnavailableException(
                TaskDObservationUnavailableException.Reason.NULL_DATA, receiverId,
                "MinecraftObservation is null");
        }
        List<String> missing = new ArrayList<>();
        if (!obs.chunkPresent(SELF_BLOCK)) missing.add("SELF(0,0)");
        if (!obs.chunkPresent(WEST_BLOCK)) missing.add("WEST(-1,0)");
        if (!obs.chunkPresent(EAST_BLOCK)) missing.add("EAST(+1,0)");
        if (!missing.isEmpty()) {
            throw new TaskDObservationUnavailableException(
                TaskDObservationUnavailableException.Reason.MISSING_PUBLISHED_CHUNK, receiverId,
                "required published substrate blocks absent: " + missing);
        }
        double[] f = obs.features();
        double[] substrate = new double[TaskDContract.SUBSTRATE_DIM];
        substrate[0] = f[SELF_BLOCK * MinecraftObservationContract.FEATURES_PER_BLOCK];
        substrate[1] = f[SELF_BLOCK * MinecraftObservationContract.FEATURES_PER_BLOCK + 1];
        substrate[2] = f[WEST_BLOCK * MinecraftObservationContract.FEATURES_PER_BLOCK];
        substrate[3] = f[WEST_BLOCK * MinecraftObservationContract.FEATURES_PER_BLOCK + 1];
        substrate[4] = f[EAST_BLOCK * MinecraftObservationContract.FEATURES_PER_BLOCK];
        substrate[5] = f[EAST_BLOCK * MinecraftObservationContract.FEATURES_PER_BLOCK + 1];
        double[] features = buildFeatures(roleIsReceiver, phaseNorm, publicCueA, publicNoise,
            substrate);
        int mask = (1 << SELF_BLOCK) | (1 << WEST_BLOCK) | (1 << EAST_BLOCK);
        return new TaskDObservation(TaskDContract.OBS_SCHEMA_ID, features, receiverId,
            receiverRole, new ChunkPos(obs.chunkX(), obs.chunkZ()), obs.sampledServerTick(),
            obs.publishedEpochId(), obs.publishedTick(), mask, false, null);
    }

    public static double[] buildFeatures(double roleIsReceiver, double phaseNorm,
                                         double publicCueA, double publicNoise,
                                         double[] substrate) {
        if (substrate == null || substrate.length != TaskDContract.SUBSTRATE_DIM) {
            throw new IllegalArgumentException("substrate must be 6-D");
        }
        double[] out = new double[TaskDContract.FULL_DIM];
        out[0] = roleIsReceiver;
        out[1] = phaseNorm;
        out[2] = publicCueA;
        out[3] = publicNoise;
        System.arraycopy(substrate, 0, out, TaskDContract.ORDINARY_DIM,
            TaskDContract.SUBSTRATE_DIM);
        for (int i = 0; i < out.length; i++) {
            if (!Double.isFinite(out[i])) {
                throw new IllegalArgumentException("non-finite Task D feature[" + i + "]=" + out[i]);
            }
        }
        return out;
    }
}
