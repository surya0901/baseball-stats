# Baseball stats

**[Live demo](https://surya0901.github.io/baseball-stats/)** Interactive charts, with the numbers written by `analysis.py --json`.

Three questions about Major League Baseball, answered with pandas from 128,598 player seasons (1871 to 2025) and 26,428 salary records (1985 to 2016).

```
pip install -r requirements.txt
python analysis.py --plot
python -m unittest discover -s tests -t .
```

Based on the [Codédex baseball tutorial](https://www.codedex.io/projects/analyze-baseball-stats-with-pandas-and-matplotlib), which loads the same tables and charts one team against the league average. This goes further on method (rates instead of totals, weighted averages, a fair comparison group) and adds the salary question.

## 1. How much has the home run changed the game?

![Home runs per 600 at-bats, 1871 to 2025](docs/home-runs.png)

A hitter with a full season of at-bats hit fewer than 4 home runs in 1919. By 1930 it was 10. In 2025 it was about 21, and the record year was 2019 at 24.4. Strikeouts rose alongside: 68 per 600 at-bats in 1950, 112 in 2000, 149 in 2025.

## 2. Does Denver's thin air still help the Rockies hit home runs?

![Rockies against the rest of the league](docs/rockies.png)

It did. From 1993 to 2001 the Rockies averaged 2.7 more home runs per 600 at-bats than everyone else. From 2002 on the average gap is essentially zero (minus 0.1). 2002 is the year the club began storing game balls in a humidor. The data is consistent with that being the cause, but it cannot prove it: this compares one team's hitters with other teams' hitters, and roster quality changes too.

## 3. Who got the money?

![Mean and median salary, 1985 to 2016](docs/salaries.png)

Mean salary rose 9.2 times, from $476,000 to $4.4 million. The median rose 3.8 times, from $400,000 to $1.5 million. The best paid tenth of players took 27 percent of all salary in 1985 and 44 percent in 2016. The typical player did well. The stars did far better.

## Method, and the mistakes it avoids

**Rates, not totals.** The league went from 8 teams and short seasons to 30 teams and 162 games. Total home runs would rise even if nothing about hitting changed. Everything is expressed per 600 at-bats, roughly one full season for a regular.

**Sum, then divide.** The league rate is total home runs over total at-bats. The tempting alternative, averaging each player's own rate, gives a pitcher with one at-bat the same weight as an everyday player with 600. A test builds exactly that case: the naive answer is 310 and the right one is 21.

**Compare with everyone else.** The Rockies line is drawn against the rest of the league, excluding the Rockies, and only for seasons the team existed. Including them in their own baseline would shrink the gap.

**Missing is not zero.** Strikeouts were not always written down. In 1884, 70% of at-bats belong to players with no strikeout figure. Dividing by every at-bat would quietly count those as zero, so the rate uses only at-bats that have a figure, and a season with fewer than half is left blank.

**Median next to mean.** Salaries are heavily skewed, so the mean alone would overstate what a typical player earned by nearly three times in 2016.

## Caveats

- Batting rows are by team, not by ballpark, so the Rockies numbers include road games. A park effect is diluted by half, which makes the pre-2002 gap more striking, not less.
- The median salary dips around 1990 (to $250,000) while the mean rises. The file covers 550 players in 1985 and 867 in 1990, and 191 of the 1990 records are exactly $100,000, so the dip likely reflects more minimum salary players being included and not a pay cut.
- Salary data stops at 2016. Figures are not adjusted for inflation.

## Data

Batting and salary tables from the [Lahman Baseball Database](https://sabr.org/lahman-database/), licensed CC BY-SA 3.0, as distributed in the [codedex-io/projects](https://github.com/codedex-io/projects) repository. Stored gzipped in `data/`, which pandas reads directly.
