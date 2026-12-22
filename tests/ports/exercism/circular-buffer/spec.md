# circular-buffer

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/circular-buffer` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 14

## Behavior

A `CircularBuffer` is a fixed-size ring buffer of capacity values, with `new_ring(capacity: s64) -> CircularBuffer` making an empty one. `ring_write(ring: *CircularBuffer, value: s64) -> bool` appends a value after the newest one and gives true, or gives false when the buffer is full. `ring_read(ring: *CircularBuffer) -> bool, s64` removes the oldest value and gives true and that value, or false and 0 when the buffer is empty; each value is read once, in the order written. `ring_overwrite(ring: *CircularBuffer, value: s64)` acts like a write when the buffer is not full and drops the oldest value before appending when it is full. `ring_clear(ring: *CircularBuffer)` removes all values and keeps the capacity, wrapping the positions around as before.

## Cases

The exercise's 14 test cases: an empty buffer fails to read; an item just written reads back; each item may be read once; items read in write order with capacity 2 (1, 2); a full buffer of capacity 1 refuses a second write; a read frees capacity for another write with capacity 1 (1 then 2); read position is kept across writes with capacity 3 (1, 2, read 1, write 3, read 2, read 3); cleared items cannot be read with capacity 1; clear frees capacity for another write with capacity 1 (write 2 reads 2); clear does nothing on an empty buffer with capacity 1 (write 1 reads 1); overwrite acts like write on a non-full buffer with capacity 2 (write 1, overwrite 2 reads 1, 2); overwrite replaces the oldest item on a full buffer with capacity 2 (write 1, 2, overwrite 3 reads 2, 3); overwrite replaces the oldest item remaining after a read with capacity 3 (write 1, 2, 3, read 1, write 4, overwrite 5 reads 3, 4, 5); an initial clear does not affect wrapping around with capacity 2 (write 1, 2, overwrite 3, 4 reads 3, 4 then read fails).

## Output

`main` runs every case, shows writes, reads and an overwrite on a capacity 3 buffer, then `circular-buffer: 14 tests passed`.