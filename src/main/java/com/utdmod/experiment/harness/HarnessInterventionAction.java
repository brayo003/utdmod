package com.utdmod.experiment.harness;

/** Request action carried by the server → client harness intervention packet. */
public enum HarnessInterventionAction {
  /** Begin executing the requested intervention. */
  START(0),
  /** Abort the intervention with the matching correlation id. */
  CANCEL(1);

  private final int id;

  HarnessInterventionAction(int id) {
    this.id = id;
  }

  public int id() {
    return id;
  }

  public static HarnessInterventionAction fromId(int id) {
    for (HarnessInterventionAction a : values()) {
      if (a.id == id) {
        return a;
      }
    }
    return START;
  }
}
