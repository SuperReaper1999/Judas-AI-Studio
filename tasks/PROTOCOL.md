# P5 CPU pilot • locked before fitting

Use SDK a38e0cfb and the existing axis-v1 body. Each reset uses the same
MT19937 position sampling as P2. Evaluate position on the original lane
and a wider unseen layout. Never train on wide. Separate speed tracking
uses the direction toward the initial goal and magnitude 0.5 to 1 m/s
from the initial gap, reversing after 1.5 seconds. No hinge dynamics.

Run 360 ticks at 120 Hz with decisions every six ticks. Score negative
mean absolute post-step target error plus penalties for absolute speed
and squared command per axis.json. Early boundary exit costs 10 per
missing decision plus 10 at exit. Higher return wins. Report primary
mean tracking error separately, charging missing steps 10. Count any
boundary as a violation. No policy recommendation unless mean tracking
error improves over authored on every applicable layout and no additional
violations occur across three training streams. Compare like units only.

Synthetic teacher uses clamped 4*position error - 2*speed or clamped
2*velocity error. Record 12 teacher episodes on seeds 0–11 per task
and a deliberately failed zero command control. Train a two-weight
tanh policy from zero with 60 supervised passes. Scratch and fine-tuned
REINFORCE each receive 48 episodes per training stream (42,43,44)
on identical seeds 100–147. Same 60 decision cap, stop on boundary.
Use Gaussian exploration before clipping. Validation every 16 episodes
on 10000–10003. Always evaluate final weights, never select on validation
or holdout. Test deterministic means on 20000–20099 once per variant.
These seed numbers were used by P2. The wide layout and reversal task
are new. Report demo costs separately. No extra interactions for
imitation-only or authored. No performance or safety claims beyond this pilot.
