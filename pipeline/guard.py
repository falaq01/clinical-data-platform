"""The guard: decides whether a count is safe to give out.

It refuses small groups. It also remembers which patients earlier answers
covered, so nobody can subtract two answers to expose a few people.
"""
MIN_COUNT = 10


class QueryGuard:
    def __init__(self):
        self.history = []  # one set of patients for each answer already given

    def check(self, patients):
        if len(patients) < MIN_COUNT:
            return "Refused: fewer than 10 patients match"

        for earlier in self.history:
            left_out = len(earlier - patients)  # in the old answer, not in this one
            added = len(patients - earlier)     # in this answer, not in the old one
            if 0 < left_out < MIN_COUNT or 0 < added < MIN_COUNT:
                return "Refused: too close to an earlier question"

        self.history.append(patients)
        return len(patients)