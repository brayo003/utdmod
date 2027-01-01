package com.utdmod.marl.phase10;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.utdmod.api.SubstrateSourceRegistry;
import com.utdmod.core.TensionManager;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Java-authoritative JSONL bridge for complete six-stage Phase 10 episodes. */
public final class Phase10BridgeCli {
    private static final Gson GSON = new GsonBuilder().disableHtmlEscaping().create();
    private static final List<Phase10Environment> ENVS = new ArrayList<>();
    private Phase10BridgeCli() {}

    public static void main(String[] args) throws Exception {
        PrintStream out = new PrintStream(System.out, true, StandardCharsets.UTF_8);
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        SubstrateSourceRegistry.disableEnforcementForTesting();
        try {
            String line;
            while ((line=in.readLine())!=null) {
                if(line.isBlank()) continue;
                Map<String,Object> result;
                try { result=handle(JsonParser.parseString(line).getAsJsonObject()); }
                catch(Exception e) { result=new LinkedHashMap<>();result.put("ok",false);
                    result.put("error",e.getClass().getSimpleName()+": "+e.getMessage()); }
                out.println(GSON.toJson(result));out.flush();
                if(Boolean.TRUE.equals(result.get("shutdown"))) break;
            }
        } finally { ENVS.clear();SubstrateSourceRegistry.enableEnforcement(); }
    }

    private static Map<String,Object> handle(JsonObject req) throws Exception {
        String cmd=req.has("cmd")?req.get("cmd").getAsString():"";
        Map<String,Object> out=new LinkedHashMap<>();
        if("hello".equals(cmd)) {
            out.put("ok",true);out.put("bridge","phase10-java-authoritative-reciprocal-v1");
            out.put("observation_schema",Phase10ObservationContract.SCHEMA_ID);
            out.put("observation_dimension",Phase10ObservationContract.FULL_DIMENSION);
            out.put("stage_names",List.of(Phase10ObservationContract.STAGE_NAMES));
            out.put("conditions",Phase10Environment.CONDITIONS);out.put("layouts",Phase10Environment.LAYOUTS);
            out.put("headless_motion","discrete branch/relay transitions; not Minecraft physical evidence");
            out.put("substrate_path","SkeletonContributionService.submit -> SubstrateEventSink.apply -> "
                +"ChunkTensionData.integrateAllSubstrateStates/published snapshots -> Phase10ObservationAdapter");
            return out;
        }
        if("reset_batch".equals(cmd)) {
            String condition=req.get("condition").getAsString(), layout=req.get("layout").getAsString();
            int delay=req.has("delay_ticks")?req.get("delay_ticks").getAsInt():0;
            if(!Phase10Environment.CONDITIONS.contains(condition)||!Phase10Environment.LAYOUTS.contains(layout))
                throw new IllegalArgumentException("unknown condition/layout");
            ENVS.clear();TensionManager.resetMetrics();List<Map<String,Object>> reset=new ArrayList<>();
            for(JsonElement e:req.getAsJsonArray("seeds")) {
                Phase10Environment env=new Phase10Environment(condition,layout,e.getAsLong(),delay);
                ENVS.add(env);reset.add(env.resetResult());
            }
            out.put("ok",true);out.put("results",reset);out.put("batch_size",reset.size());return out;
        }
        if("step_batch".equals(cmd)) {
            var actions=req.getAsJsonArray("actions");
            if(actions.size()!=ENVS.size()) throw new IllegalArgumentException("batch size mismatch");
            List<Map<String,Object>> result=new ArrayList<>();
            for(int i=0;i<ENVS.size();i++) result.add(ENVS.get(i).stepStage(actions.get(i).getAsInt(),
                req.has("delay_ticks")?req.get("delay_ticks").getAsInt():0));
            out.put("ok",true);out.put("results",result);return out;
        }
        if("shutdown".equals(cmd)){out.put("ok",true);out.put("shutdown",true);return out;}
        throw new IllegalArgumentException("unknown command "+cmd);
    }
}
