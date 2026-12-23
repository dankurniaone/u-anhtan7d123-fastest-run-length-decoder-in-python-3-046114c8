import os

# Counts are mostly small, so look them up in a dict instead of calling
# int() on every token. A count that is not in the dict yet (anything
# above 15, or a large one) goes through __missing__ once, gets parsed
# with int(), and is cached for the rest of the run.
class Counts(dict):
    def __missing__(self, key):
        value = int(key)
        self[key] = value
        return value

COUNTS = Counts({b'1': 1, b'2': 2, b'3': 3, b'4': 4, b'5': 5, b'6': 6,
                 b'7': 7, b'8': 8, b'9': 9, b'10': 10, b'11': 11,
                 b'12': 12, b'13': 13, b'14': 14, b'15': 15})

# RUNS[c][n] is the decoded run for letter c (0=a .. 25=z) repeated n
# times, for n below 16. Building the table once up front is cheaper
# than multiplying a one-character string for every pair in the input,
# and joining str pieces then encoding once beats joining bytes.
RUNS = []
for i in range(26):
    letter = chr(97 + i)
    RUNS.append(tuple(letter * n for n in range(16)))

# One table turns every letter into a space, so splitting the result
# leaves just the count tokens. The other shifts letters down to
# 0..25 while deleting digits and the trailing newline, which leaves
# one index byte per pair.
TO_SPACE = bytes.maketrans(b'abcdefghijklmnopqrstuvwxyz', b' ' * 26)
TO_INDEX = bytes.maketrans(b'abcdefghijklmnopqrstuvwxyz', bytes(range(26)))

def main():
    # Local alias: the expansion below looks this up once per pair,
    # and a closure variable beats a module global there.
    runs = RUNS
    name = os.listdir('/input')[0]
    fd = os.open('/input/' + name, os.O_RDONLY)
    data = os.read(fd, 4194304)
    if len(data) == 4194304:
        # The limits cap the input far below 4 MiB, so this only runs
        # if that ever stops being true. Keep reading, don't truncate.
        chunks = [data]
        while True:
            chunk = os.read(fd, 4194304)
            if not chunk:
                break
            chunks.append(chunk)
        data = b''.join(chunks)

    if len(data) > 1 and data[-1] == 10:
        # Translated, the input is " 3 12\n" shaped: dropping the
        # first space and the newline lets split(b' ') skip the
        # whitespace scanning that split() would do.
        tokens = data.translate(TO_SPACE)[1:-1].split(b' ')
    else:
        tokens = data.translate(TO_SPACE).split()

    # Dict lookup wins for one-digit counts. When most counts have
    # two digits (input bytes per pair above 2.8), hashing two-byte
    # tokens costs more than int() parsing them, so switch.
    if len(data) * 5 > len(tokens) * 14:
        counts = map(int, tokens)
    else:
        counts = map(COUNTS.__getitem__, tokens)

    indexes = data.translate(TO_INDEX, b'0123456789\n')
    parts = [runs[c][n] if n < 16 else chr(97 + c) * n
             for c, n in zip(indexes, counts)]
    parts.append('\n')
    out = ''.join(parts).encode()

    # No close() calls: os.write hands the bytes to the kernel
    # directly and the process exits right after, which closes
    # both descriptors.
    fd = os.open('/output/' + name[:-2] + 'out',
                 os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    written = os.write(fd, out)
    if written < len(out):
        view = memoryview(out)
        while written < len(out):
            written += os.write(fd, view[written:])


main()
