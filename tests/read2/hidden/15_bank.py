def cents(s):
    d, c = s.split(b".")
    return int(d) * 100 + int(c)

def money(v):
    return b"%d.%02d" % (v // 100, v % 100)

def solve(data):
    acc, out = {}, []
    for line in data.split(b"\n")[:-1]:
        t = line.split()
        if t[0] == b"deposit":
            acc[t[1]] = acc.get(t[1], 0) + cents(t[2])
        elif t[0] == b"withdraw":
            v = cents(t[2])
            if t[1] not in acc:
                out.append(b"no account: " + t[1])
            elif acc[t[1]] < v:
                out.append(b"insufficient funds: " + t[1])
            else:
                acc[t[1]] -= v
        elif t[0] == b"transfer":
            v = cents(t[3])
            missing = [n for n in (t[1], t[2]) if n not in acc]
            if missing:
                out.append(b"no account: " + missing[0])
            elif acc[t[1]] < v:
                out.append(b"insufficient funds: " + t[1])
            else:
                acc[t[1]] -= v
                acc[t[2]] += v
        else:
            for name in sorted(acc):
                out.append(name + b" " + money(acc[name]))
    return b"".join(l + b"\n" for l in out), 0

TESTS = [
    b"deposit alice 100.00\ndeposit bob 5.50\nwithdraw bob 6.00\ntransfer alice bob 20.25\nwithdraw carol 1.00\nreport\n",
    b"report\n",
    b"deposit Zed 0.05\ndeposit amy 0.50\ntransfer amy Zed 0.50\nwithdraw amy 0.00\nreport\ntransfer amy nobody 1.00\ntransfer x y 1.00\nreport\n",
    b"deposit a 1000000.00\n" * 30 + b"withdraw a 1000000.00\n" * 29 + b"withdraw a 999999.99\nreport\nwithdraw a 0.02\nreport\n",
    b"deposit bob 10.00\ntransfer bob carol 1.00\nwithdraw bob 10.01\nwithdraw bob 10.00\nreport\ndeposit carol 3.07\ntransfer carol bob 3.07\nreport\n",
]
