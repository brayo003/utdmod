# OWNER AUTHORIZATION — UTD Live Validation Campaign (Run 1)

Status: **AUTHORIZED**
Recorded: 2026-11-21
Recorded by: incoming agent
Governing document: `demo/slim/live_campaign` (Campaign v2 + amendments A–L)

## Authorization statement

The repository owner has explicitly authorized the incoming agent to execute
Run 1 of the live Minecraft validation campaign autonomously, including
launching a local Minecraft client and dedicated server, operating the
research harness, and driving in-world actions through Baritone.

The authorization was given in the owner's own words in the campaign session:

> "yes. and remember, most of the work is live minecraft execution. so you
> will have to rely on sklauncher and inside you will find the utd instance.
> and also you will be using the baritone for carrying out in world action.
> i am not going to do anything, so you will setup the server, you can use
> the client for controlling the baritone and observing the world from
> client, I will not be a part of this research."

and confirmed with:

> "proceed"

## Authorized scope (per amendment K)

This authorization is limited to:

- Disposable test worlds only.
- Local controlled Minecraft 1.20.4 runtime.
- Initial scope no greater than 64 loaded regions.
- No production or shared server.
- No deployment to real users.
- No 1,024-region campaign.
- Stop at the end of Run 1.

## Constraints acknowledged

- Run 1 is autonomous; the owner does not participate.
- In-game actions use the research harness (`/utdharness`) backed by Baritone.
- No production source modifications during an active experiment.
- No tuning of simulation equations, coefficients, thresholds, or rates.
- Simulation-semantics defects stop the campaign and are reported to the owner
  (Section 13.2).
- Run 2 (owner verification/polish) is explicitly out of scope.

## Resolution of B-27 ambiguity

Amendment K required one unambiguous authorization status. This file, together
with the authorization block at the top of `demo/slim/live_campaign`, is that
single status: **the owner has authorized Run 1 within the scope above.**
The conflicting wording in the appended `LIVE_TEST_READINESS.md` is superseded
for this run by this explicit owner authorization.
