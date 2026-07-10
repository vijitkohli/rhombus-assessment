"""Generate a test CSV of fake names + email addresses.

Usage:
    python scripts/gen_data.py <rows> [output_path]

Examples:
    python scripts/gen_data.py 1000000 files/million_test.csv
    python scripts/gen_data.py 1000    files/large_test.csv
"""

import csv
import random
import sys

FIRST = ['John', 'Jane', 'Alice', 'Bob', 'Carol', 'David', 'Eve', 'Frank',
         'Grace', 'Henry', 'Ivy', 'Jack', 'Kate', 'Leo', 'Mia', 'Noah',
         'Olivia', 'Paul', 'Quinn', 'Ruby', 'Sam', 'Tina', 'Uma', 'Victor',
         'Wendy', 'Xander', 'Yara', 'Zach']
LAST = ['Doe', 'Smith', 'Brown', 'Jones', 'Lee', 'Wong', 'Patel', 'Garcia',
        'Kim', 'Nguyen', 'Muller', 'Rossi', 'Silva', 'Khan', 'Ali', 'Ivanov',
        'Chen', 'Lopez', 'Young', 'Hall']
DOMAINS = ['example.com', 'domain.com', 'website.org', 'mail.net',
           'company.io', 'test.co']


def main():
    rows = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    out = sys.argv[2] if len(sys.argv) > 2 else 'files/generated.csv'

    with open(out, 'w', newline='') as fh:
        writer = csv.writer(fh)
        writer.writerow(['id', 'name', 'email'])
        for i in range(1, rows + 1):
            f = random.choice(FIRST)
            l = random.choice(LAST)
            sep = random.choice(['.', '_', ''])
            email = f'{f.lower()}{sep}{l.lower()}{random.randint(1, 99)}@{random.choice(DOMAINS)}'
            writer.writerow([i, f'{f} {l}', email])

    print(f'Wrote {rows} rows to {out}')


if __name__ == '__main__':
    main()
