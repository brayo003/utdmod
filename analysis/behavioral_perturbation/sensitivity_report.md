# Coefficient sensitivity (production baseline retained)

Integration: `INTEGRATION_DT_SECONDS=0.25` (live cadence every 5 Minecraft ticks ≈ 0.25s/step).

No production coefficients were changed.

| Param | Scale | Notable |
|---|---|---|
| sBuildGain | 0.5 | s_final=0.508134802855997, d_final=0.16836718676924986, m_final=0.2802019772331513 |
| sBuildGain | 1.0 | s_final=0.5161380117926366, d_final=0.16836718676924986, m_final=0.2802019772331513 |
| sBuildGain | 1.5 | s_final=0.5240117433281339, d_final=0.16836718676924986, m_final=0.2802019772331513 |
| sImpulseGain | 0.5 | s_final=0.0, d_final=0.004073652800636067, m_final=0.0 |
| sImpulseGain | 1.0 | s_final=0.0, d_final=0.0041765584162085445, m_final=0.0 |
| sImpulseGain | 1.5 | s_final=0.0, d_final=0.0042070241256118275, m_final=0.0 |
| memoryQualificationSeconds | 0.5 | s_final=0.5, d_final=5.437713321029172E-4, m_final=0.09631402921871061 |
| memoryQualificationSeconds | 1.0 | s_final=0.5, d_final=5.420416500779613E-4, m_final=0.058898753513521675 |
| memoryQualificationSeconds | 1.5 | s_final=0.5, d_final=5.401708101101739E-4, m_final=0.020525452458207562 |
| depthLedgerActivationGain | 0.5 | s_final=0.5, d_final=0.01278419134559629, m_final=0.020328555554993476 |
| depthLedgerActivationGain | 1.0 | s_final=0.5, d_final=0.013330783659143048, m_final=0.02033788665518299 |
| depthLedgerActivationGain | 1.5 | s_final=0.5, d_final=0.013877297128844092, m_final=0.020347212798863347 |
| sBurstGain | 0.5 | s_final=0.0, d_final=0.0041765584162085445, m_final=0.0 |
| sBurstGain | 1.0 | s_final=0.0, d_final=0.0041765584162085445, m_final=0.0 |
| sBurstGain | 1.5 | s_final=0.0, d_final=0.0041765584162085445, m_final=0.0 |
