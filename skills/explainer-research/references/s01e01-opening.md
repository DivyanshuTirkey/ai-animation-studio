# S01E01 opening research and storyboard handoff

Artifact THM-S01E01-OPENING v0.1. Written example for the draft Explainer Research skill. Review status is draft. Beat durations are planning estimates.

**Viewer promise.** Show how a tap in one browser can become a message in another. The viewer should be able to explain what the sending browser, chat service, and receiving browser each do.

**Representative case.** Two open browser tabs already have active WebSocket connections to a simple chat service. The example defines the application so that it sends a selected message to the recipient's browser when both are online. The diagram abstracts the intervening infrastructure. Authentication, offline delivery, routing, and transport setup can be handled in later beats if needed.

### Claim ledger

| Claim | Evidence and scope | Spoken and visual use | Editorial decision |
| --- | --- | --- | --- |
| MSG-01 · A browser can queue text on an established WebSocket. | [WHATWG WebSockets Standard, send() algorithm](https://websockets.spec.whatwg.org/#dom-websocket-send) and [MDN WebSocket reference, instance methods](https://developer.mozilla.org/en-US/docs/Web/API/WebSocket#instance_methods). The button behavior is this chat example's implementation. | Show the tap, then show a data marker queue on the sender side. The UI says “Sending” while the marker waits. | Supported for the case. A click or local queue alone does not establish delivery. |
| MSG-02 · The chat service receives the data and relays it to the selected recipient's browser. | The [WHATWG WebSocket interface introduction](https://websockets.spec.whatwg.org/#the-websocket-interface) supports browser-to-server bidirectional communication. The relay and recipient choice are explicitly defined behavior of the example app. | Use two diagram links with a service in between. Show the service receive the marker before it sends a marker onwards. | Use with “in this example.” Keep server-side selection distinct from the transport protocol. |
| MSG-03 · The receiving browser gets a message event and the chat page displays its content. | [WHATWG WebSocket feedback from the protocol](https://websockets.spec.whatwg.org/#feedback-from-the-protocol) and [MDN WebSocket reference, events](https://developer.mozilla.org/en-US/docs/Web/API/WebSocket#events). The bubble is an example application response. | The recipient bubble appears on the receive beat. A restrained cue may mark the bubble reveal in the finished mix. | Supported for the defined app. A browser event is distinct from a read receipt or an OS notification. |
| MSG-04 · Every message crosses an ocean, takes the same route, or is delivered directly from the sender to the recipient. | This example specifies app roles and working connections. The cited browser API does not determine physical distance or topology. [RFC 6455, protocol overview](https://www.rfc-editor.org/rfc/rfc6455.html#section-1.2) describes the protocol exchange. | Avoid a universal ocean crossing, a fixed sequence of router hops, or an unexplained bypass of the service. | Omit from the opening. |
| MSG-05 · This example establishes end-to-end encryption. | [RFC 6455, connection confidentiality and integrity](https://www.rfc-editor.org/rfc/rfc6455.html#section-10.6) describes TLS between WebSocket peers. This example has two connections and defines no end-to-end cryptographic layer. | Omit lock icons and claims about server visibility or confidentiality. | Omit from the opening. |

### Worked beat plan

Use the stable colours and labels of the two devices throughout. Identify the text tile as a visual stand-in for application data before moving it. Keep the diagram free of equipment and labels that the narrator has yet to explain.

| Beat | Approx. window | Draft spoken anchor | Picture and cue | Claims |
| --- | --- | --- | --- | --- |
| B01 · Observable event | 0–7 s | “You tap Send. A moment later, the same words appear on another screen. What happens between those two moments?” | Tight view of the tap, then the other screen. The second screen can appear as a preview of the outcome. Match the tap cue to the button state change. | MSG-01, MSG-03 |
| B02 · Define this case | 7–15 s | “Take a simple browser chat. Both people are online. Each browser already has a connection to the chat service.” | Expand the existing device shapes into a stable three-node view with separate links to the service. Keep the topology on screen. | MSG-02 |
| B03 · Explain the handoff | 15–30 s | “When you send, your browser queues the text as data. The chat service receives it, chooses the other person, and passes the message to their browser.” | Replay the tap through the sender and service. Show the data tile waiting briefly, reaching the service, then continuing along the second link. Keep labels steady. Give each transfer enough time to follow. | MSG-01, MSG-02 |
| B04 · Resolve | 30–38 s | “Their chat page gets the message and draws a new bubble. What looked like one action was a series of handoffs.” | The received tile becomes the original chat bubble. Share the reveal frame with its quiet cue. Hold the full diagram during the payoff. | MSG-03 |

The local fixture builder at `production/experiments/audio_explainer_fixture/build.py` uses ordinary shapes, state changes, and narration-based spotting at 24 fps. The proposed shot grammar fits those primitives. Resolve picture and cue frames from a newly recorded and approved take. In checkouts that contain the prototype, see `docs/checkpoints/tgh-audio-spotting.md` for the creative and technical sync checks.

### Review pass

- **Layer and scope check.** A moving glow on a world map suggests a physical route. Remove the world map here. In a later physical-network beat, use a qualified example and distinguish a logical link from its underlying route.
- **State check.** Putting “Delivered” on the sender screen at the instant of the click implies an acknowledgement that the example has not modeled. Use “Sending” there and reveal the recipient state only in the receiving beat.
- **Causal check.** A single unchanged tile can suggest the same network packet traverses the service. Treat the tile as message identity and show two separate transfer actions, with a visible receive-and-relay step at the middle node.
- **Viewer check.** After one playback, ask which actor passes the message onwards and whether the diagram says all messages take one physical route. The draft was checked against the cited protocol and the fixture's available primitives. It has no new render, audience response or approval yet.
