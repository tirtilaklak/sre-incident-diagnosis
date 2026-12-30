"""Check reported aggregate arithmetic against the public SREGym margins."""
from fractions import Fraction
from historical import PAIR, frontier, public, require

# Source: private historical workbook, aggregate reported in recount.md.
REPORTED_OTHER = 69


def shares(other, margins, joint, feasible):
    require(type(other) is int and other in feasible, 'Infeasible aggregate')
    passed_both = sum(row[0] for row in margins.values())
    pair_both = sum(row[p] for row in joint.values() for p in PAIR)
    total = sum(row[2] for row in margins.values())
    pair = total - other
    return (Fraction(other, total), Fraction(other, other + passed_both - pair_both),
            Fraction(pair, pair + pair_both))


def main():
    margins, joint = public()
    feasible = {row[0] for row in frontier(margins, joint)}
    print('Reported input from the private workbook:', REPORTED_OTHER)
    a, b, c = shares(REPORTED_OTHER, margins, joint, feasible)
    for label, value in zip(('Location share on eleven', 'Within eleven', 'Within pair'), (a,b,c)):
        print(f'{label}: {float(100*value):.1f}%')


if __name__ == '__main__':
    main()
