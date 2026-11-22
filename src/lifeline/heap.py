# binary min-heap on (key, item) pairs; keys are tuples compared with <
class MinHeap:
    def __init__(self):
        self.a = []
        self.comps = 0
        self.moves = 0
        self.pushes = 0
        self.pops = 0

    def __len__(self):
        return len(self.a)

    def push(self, key, item):
        a = self.a
        a.append((key, item))
        i = len(a) - 1
        self.pushes += 1
        while i > 0:
            p = (i - 1) // 2
            self.comps += 1
            if a[i][0] < a[p][0]:
                a[i], a[p] = a[p], a[i]
                self.moves += 2
                i = p
            else:
                break

    def peek(self):
        return self.a[0]

    def pop(self):
        a = self.a
        top = a[0]
        last = a.pop()
        self.pops += 1
        if a:
            a[0] = last
            self.moves += 1
            i, n = 0, len(a)
            while True:
                l = 2 * i + 1
                if l >= n:
                    break
                c = l
                if l + 1 < n:
                    self.comps += 1
                    if a[l + 1][0] < a[l][0]:
                        c = l + 1
                self.comps += 1
                if a[c][0] < a[i][0]:
                    a[c], a[i] = a[i], a[c]
                    self.moves += 2
                    i = c
                else:
                    break
        return top

    def report(self, ops):
        if ops is not None:
            ops["comparisons"] = ops.get("comparisons", 0) + self.comps
            ops["moves"] = ops.get("moves", 0) + self.moves
            ops["queue_ops"] = ops.get("queue_ops", 0) + self.pushes + self.pops
