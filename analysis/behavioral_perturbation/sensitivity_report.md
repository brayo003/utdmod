# Coefficient sensitivity (production baseline retained)

Integration: `INTEGRATION_DT_SECONDS=0.25` (live cadence every 5 Minecraft ticks ≈ 0.25s/step).

No production coefficients were changed.

| Param | Scale | Notable |
|---|---|---|
| sBuildGain | 0.5 | s_final=0.5081345898687285, d_final=0.16835224125883957, m_final=0.2754253901872543 |
| sBuildGain | 1.0 | s_final=0.5161375927060742, d_final=0.16835224125883957, m_final=0.2754253901872543 |
| sBuildGain | 1.5 | s_final=0.524011124864148, d_final=0.16835224125883957, m_final=0.2754253901872543 |
| sImpulseGain | 0.5 | s_final=0.0, d_final=0.004073652800636067, m_final=0.0 |
| sImpulseGain | 1.0 | s_final=0.0, d_final=0.0041765584162085445, m_final=0.0 |
| sImpulseGain | 1.5 | s_final=0.0, d_final=0.0042070241256118275, m_final=0.0 |
| memoryQualificationSeconds | 0.5 | s_final=0.5, d_final=5.437253422681553E-4, m_final=0.09527265945267635 |
| memoryQualificationSeconds | 1.0 | s_final=0.5, d_final=5.420121279466688E-4, m_final=0.058255696676147196 |
| memoryQualificationSeconds | 1.5 | s_final=0.5, d_final=5.401605588205708E-4, m_final=0.02029918308699745 |
| depthLedgerActivationGain | 0.5 | s_final=0.5, d_final=0.012579254890666724, m_final=0.005576955847927811 |
| depthLedgerActivationGain | 1.0 | s_final=0.5, d_final=0.013123178829263919, m_final=0.005583150383146809 |
| depthLedgerActivationGain | 1.5 | s_final=0.5, d_final=0.013667024915800031, m_final=0.005589342254418543 |
| sBurstGain | 0.5 | s_final=0.0, d_final=0.0041765584162085445, m_final=0.0 |
| sBurstGain | 1.0 | s_final=0.0, d_final=0.0041765584162085445, m_final=0.0 |
| sBurstGain | 1.5 | s_final=0.0, d_final=0.0041765584162085445, m_final=0.0 |
