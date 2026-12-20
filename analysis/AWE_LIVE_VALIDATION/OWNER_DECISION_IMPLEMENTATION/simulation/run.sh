#!/usr/bin/env bash
# Reproduce the independent cross-audit succession simulation.
# Compiles only the analysis simulator; production source is untouched.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
SIM_ROOT="$REPO_ROOT/analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_IMPLEMENTATION/simulation"
WORK="${TMPDIR:-/tmp}/cross_audit_sim"
INIT="$WORK/print_test_runtime_classpath.gradle"
CLASSES="$WORK/classes"

mkdir -p "$WORK" "$CLASSES"
cat > "$INIT" <<'GRADLE'
allprojects {
    afterEvaluate { p ->
        if (p.plugins.hasPlugin('java')) {
            p.tasks.register('printTestRuntimeClasspath') {
                doLast { println p.sourceSets.test.runtimeClasspath.asPath }
            }
        }
    }
}
GRADLE

CP="$(cd "$REPO_ROOT" && ./gradlew -q printTestRuntimeClasspath -I "$INIT" 2>/dev/null | tail -1)"
if [[ -z "$CP" ]]; then
    echo "Failed to resolve test runtime classpath" >&2
    exit 1
fi

javac -cp "$CP" -d "$CLASSES" \
    "$SIM_ROOT/com/utdmod/ecology/CrossAuditSuccessionSim.java" 2>&1 | grep -v '^Note:' || true

java -cp "$CLASSES:$CP" com.utdmod.ecology.CrossAuditSuccessionSim "$SIM_ROOT" "$SIM_ROOT/configs"
