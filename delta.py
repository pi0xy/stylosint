import statistics


def stats(vectors):
    means = []
    stdevs = []
    for column in zip(*vectors):
        means.append(statistics.mean(column))
        stdevs.append(statistics.pstdev(column))
    return means, stdevs


def z_scores(vector, means, stdevs):
    scores = []
    for value, mean, stdev in zip(vector, means, stdevs):
        if stdev == 0:
            scores.append(0.0)
        else:
            scores.append((value - mean) / stdev)
    return scores


def delta(z1, z2):
    return sum(abs(a - b) for a, b in zip(z1, z2)) / len(z1)
