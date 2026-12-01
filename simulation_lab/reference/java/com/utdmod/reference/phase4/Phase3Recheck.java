package com.utdmod.reference.phase4;

import com.utdmod.reference.actuator.ActuatorParityHarness;
import com.utdmod.reference.contract.ContractVerifier;
import com.utdmod.reference.event.EventPathwayVerifier;
import com.utdmod.reference.experiment.ExperimentFramework;
import com.utdmod.reference.path.PathParityHarness;
import com.utdmod.reference.persistence.PersistenceVerifier;
import com.utdmod.reference.region.RegionParityHarness;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Locale;

/**
 * Re-runs the complete Phase 3 verification suite into a Phase 4 directory.
 *
 * <p>This is the pre-freeze integrity check: it proves the production contract and all Phase 3
 * harnesses still pass without overwriting any Phase 3 report.
 */
public final class Phase3Recheck {
    private Phase3Recheck() {}

    public static void main(String[] args) throws Exception {
        Path root = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path base = root.resolve("simulation_lab/reference/phase4/manifests/phase3_recheck");
        Files.createDirectories(base);

        ContractVerifier.Check contract = ContractVerifier.verify(
            root, ContractVerifier.defaultManifest(root));
        System.out.println(contract.summary());
        if (!contract.ok) {
            contract.problems.forEach(p -> System.err.println("  " + p));
            System.err.println("Refusing Phase 3 recheck: production source contract changed.");
            System.exit(2);
        }

        RegionParityHarness.Summary regions = RegionParityHarness.run(root, base.resolve("regions"));
        output("REGION", regions.fixtures, regions.comparisons, regions.failures, regions.failedChecks);

        PathParityHarness.Summary paths = PathParityHarness.run(root, base.resolve("paths"));
        output("PATH", paths.fixtures, paths.comparisons, paths.failures, paths.failedChecks);

        Files.createDirectories(base.resolve("persistence"));
        PersistenceVerifier.Summary persistence =
            PersistenceVerifier.run(root, base.resolve("persistence"));
        output("PERSISTENCE", persistence.cases, persistence.checks, persistence.failures,
            persistence.failedChecks);

        Files.createDirectories(base.resolve("actuators"));
        ActuatorParityHarness.Summary actuators =
            ActuatorParityHarness.run(root, base.resolve("actuators"));
        output("ACTUATOR", actuators.fixtures, actuators.comparisons, actuators.failures,
            actuators.failedChecks);

        Files.createDirectories(base.resolve("events"));
        EventPathwayVerifier.Summary events = EventPathwayVerifier.run(root, base.resolve("events"));
        output("EVENT", events.pathways, events.checks, events.failures, events.failedChecks);

        Files.createDirectories(base.resolve("experiments"));
        ExperimentFramework.Summary framework =
            ExperimentFramework.run(root, base.resolve("experiments"));
        output("EXPERIMENT-FRAMEWORK", framework.experiments, framework.checks,
            framework.failures, framework.failedChecks);
        System.out.printf(Locale.ROOT,
            "  classes[A=%d,B=%d,C=%d,D=%d] readiness=%s%n",
            framework.classA, framework.classB, framework.classC, framework.classD,
            framework.readinessCounts);

        int failures = regions.failures + paths.failures + persistence.failures
            + actuators.failures + events.failures + framework.failures;
        System.out.printf(Locale.ROOT, "PHASE 3 RECHECK SUMMARY: failures=%d%n", failures);
        if (failures > 0) {
            System.exit(1);
        }
    }

    private static void output(String label, long units, long checks, int failures,
                               java.util.List<String> failedChecks) {
        System.out.printf(Locale.ROOT,
            "%-22s units=%d checks=%d failures=%d%n", label, units, checks, failures);
        for (String failure : failedChecks) {
            System.out.println("  FAIL " + failure);
        }
    }
}
