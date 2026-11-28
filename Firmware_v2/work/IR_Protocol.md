# Working IR protocol A3 (2026-10-22)

A3 replaces A2 (90 data bits, 2026-10-09). The frame is shorter, so a weak signal is less likely to lose the tail of the frame in the TSOP38238's automatic gain control.

**Compatibility**
- A3 cannot talk to A2, nor to the original 36-symbol frame (`../../IR_Protocol.md`, `../baseline-20261009/IR_Protocol.md`).
- Every participating orb must run A3.

|Field|Bits|Encoding|
|---|---:|---|
|Magic/version|4|0xB|
|Orb ID|2|0=red, 1=green, 2=blue; 3 rejected|
|Pour event|12|Low 12 bits of a counter. The counter starts from a random boot seed and is incremented for each new pour. Receivers only compare it for equality.|
|Elapsed step|4|0..10 = 0, 500, ..., 5000 milliseconds (always a multiple of 500 ms)|
|Red|8|RGB captured at the start of the pour|
|Green|8|Same|
|Blue|8|Same|
|CRC-8|8|Polynomial 0x07, initial 0, no final XOR|

**Bit order and CRC**
- All fields are sent most-significant bit first.
- The CRC runs over 6 bytes: `magic<<4 | id`, `event>>4`, `(event&0xF)<<4 | step`, R, G, B.
- Data is 54 bits, with one START before and one STOP after: 56 RMT symbols in total.
- The source of truth is `include/OrbProtocol.h`.

**Timing and decoding**
- START is a 9000 µs pulse and a 4500 µs gap.
- Each data bit is a 560 µs pulse, followed by a 560 µs gap for 0 or a 1690 µs gap for 1.
- STOP is a 560 µs pulse.
- Timing tolerance is ±250 µs.
- The TSOP38238 output is active LOW. The parser checks polarity, frame length, pulse durations, the STOP pulse, magic, ID, the elapsed range and the CRC.
- A frame lasts 74.6–135.6 ms, well inside the 500 ms sending interval. A2 was 114.9–216.6 ms.

**Carrier (adjustable)**
- Default: 38 kHz, 33 % duty.
- The hardware is fixed, so the range is tuned in software:
  - A lower duty weakens the 38 kHz component that the TSOP responds to.
  - A carrier away from 38 kHz falls outside the receiver's band-pass filter.
- Change it over USB serial with `ir <duty%> [carrierHz]`. The allowed ranges are 1–50 % and 30000–46000 Hz.
- The value is kept in flash (NVS) and survives OFF and battery sleep. `ir` alone prints the current value.

**Channels and buffers**
- IR TX uses RMT channel 0 (one 48-word block, streamed). LED TX uses channel 1.
- IR RX uses channel 4 with two blocks (96 words) and a 4096-byte ring buffer.
- If a frame is stopped half-way, the TX channel is reinstalled (2026-10-22 fix A1).

**Sending**
- The sender does not wait for an ACK. It fades even without a receiver.
- It sends step 0 immediately, then one packet per 500 ms step, including step 10 (5000 ms) before finishing.
- Returning upright, or the reset gesture, interrupts the frame in flight and stops further sending.
- A **shake in any orientation** is the reset gesture (upside down is the giving gesture). It starts a 3-second reset. An optional gate, `kShakeNeedsUpsideDown`, accepts a shake only while upside down; it is off by default.

**Receiving**
- The receiver observes the first frame of an event without backfilling the event's past.
- Each later increasing step adds incoming RGB × eligibleCredit / 5000. Fractional remainders are kept.
- A packet contributes at most 500 ms.
- Duplicates and decreasing steps add nothing.
- A gap over 750 ms starts a new observed interval and adds no missing credit.
- Rapid queued bursts under 150 ms are not treated as fresh contact.
- Frames carrying the orb's own ID (reflections) are counted as SELF and ignored.

**While giving or resetting**
- Packets are drained and discarded.
- The first eligible packet after an excluded interval re-establishes contact, without adding the excluded interval.
- No simultaneous two-orb sending and no ACK are implemented.
