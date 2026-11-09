package com.utdmod.experiment.harness;

/** The controlled gameplay intervention categories supported by the harness. */
public enum HarnessProtocolType {
  /** Break a predefined set of blocks inside a designated chunk. */
  MINING,
  /** Traverse a predefined route without intentional mining or construction. */
  MOVEMENT,
  /** Place blocks according to a predefined layout (limitation: no reliable executor yet). */
  CONSTRUCTION
}
