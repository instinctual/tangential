# Native Jog in Batch Play and Timeline

On 2026-12-07, the operator tested the same clip on `ws104` with a real Tangent Element Mf, Tangent Hub, and Flare 2027.2.1's shipped profile. The operator confirmed the capture order was Batch Play first, then Timeline.

| How the clip was opened | What the operator saw | Native Jog messages from Hub to Flare |
| --- | --- | --- |
| Batch Play | Play and Stop worked. With playback stopped partway through the clip, both the outer ring and the horizontal trackball left the playhead stationary. | 11 during the ring test (7 steps forward, 4 backward) |
| Timeline | The outer ring moved the playhead. | 24 during the ring test (19 steps forward, 5 backward) |
| Timeline → Fullscreen Player | With the same clip stopped partway through, the outer ring moved the playhead. | Operator check only |

Both captured runs used the same live Flare connection. Each included a press and release for Play and for Stop. The trackball observation came from a separate hands-on check. [Decoded runs](mf-transport.json) · [Hub traffic](mf-tipc.pcap) · [Mf USB traffic](mf-usb.pcap)

The shipped profile assigns the ring and horizontal trackball to the same transport control in all 37 Mf modes. The capture shows that Hub sent signed Jog steps in Batch Play. The observed difference is how the player responded when opened from Batch. For frame-by-frame review on this build, open the clip from the Timeline, including its Fullscreen Player. [Profile and connection details](preflight.json)

The operator reported the KnobX1 symptom before the v0.12 page change. The real Mf was used for the comparison above. KnobX1 tap-to-Play and hold-to-Stop in Batch Play remain unverified.
