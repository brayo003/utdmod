package com.utdmod.tension;

/**
 * Read-only metric bridge for the experimental gameplay harness.
 *
 * <p>Organization and erosion are computed by the same {@code FieldDerivative} helpers the
 * production integrator uses, but with a zero external input because observation happens outside
 * the integration step where the discrete impulse is unavailable. This makes the values a faithful
 * read of the current field shape rather than a re-derivation of the integrator.
 *
 * <p>This class exists only because those helpers are package-private; the harness must not
 * duplicate the equations.
 */
public final class HarnessFieldMetrics {

  private HarnessFieldMetrics() {}

  /** Weighted organization of the field shape in [0,1]; see {@code FieldDerivative}. */
  public static double organization(SubstrateState state, SpatialStencil stencil) {
    return FieldDerivative.computeFieldOrganization(
        state.getActivation(), state.getBaseline(), state.getFieldDepth(),
        stencil, 0.0, state.getTransport());
  }

  /** Weighted erosion proxy of the field shape in [0,1]; see {@code FieldDerivative}. */
  public static double erosion(SubstrateState state, SpatialStencil stencil) {
    return FieldDerivative.computeFieldErosion(
        state.getActivation(), state.getBaseline(), state.getFieldDepth(),
        stencil, 0.0, state.getTransport());
  }

  /**
   * Diffusion contribution: the magnitude of the activation Laplacian. This is the spatial
   * smoothing pressure acting on the chunk (larger = stronger diffusive pull toward neighbours).
   */
  public static double diffusion(SubstrateState state, SpatialStencil stencil) {
    return Math.abs(stencil.activationLaplacian);
  }
}
