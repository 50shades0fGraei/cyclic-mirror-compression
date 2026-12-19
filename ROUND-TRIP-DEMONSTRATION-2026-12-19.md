# Round-Trip Demonstration — Cyclic Mirror Compressor

Randall Lujan, 2026-12-19. Broad terminology, exact numbers.
Mechanism details stay protected until licensing terms are in
place.

## The example

Alice in Wonderland, entire book: 138,937 bytes.

## What happens, in broad terms

1. The book becomes one number stream.
2. The stream is mirrored and consolidated tier by tier,
   each tier counted, until it folds to a six-digit PIN:
   882288, with character amounts at every tier
   (277874 down to 3).
3. The fixed payload for the whole book is 143 characters —
   a 99.897% payload-size reduction.
4. Decoding the packet rebuilds the book exact, hash for
   hash: SHA-256 in = SHA-256 out (21229bfebb374e13).
   Not one character different. That is the round trip.

## Claim, exactly as demonstrated

Lossless validated. 99.897% payload-size reduction on the
entire book. Exact round trip.

## What we do not claim

We do not claim rebuild from the 143-character payload alone,
and we do not claim a measured packet ratio of 0.01. The
packet that rebuilds today is larger than the payload; the
payload is the address and fingerprint of the fold. Anyone
evaluating can run the same joint test on their own data:
exactness and size together, in the open.

## Offer

Give us one data set — yours — and we run the round trip on
it in front of you. The number decides.
