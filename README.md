# Thermal cycling reliability of a BGA package

This project uses finite element analysis in ANSYS Mechanical to study why the solder
joints under a chip package wear out when the temperature goes up and down, and how much
the choice of circuit board changes that. The package is a small ball grid array (BGA),
which means it is attached to the board by a grid of tiny solder balls instead of metal
legs.

![Schematic of the package: cross-section, board from above, and the critical corner ball](figures/schematic.png)

*The package studied here, drawn to scale. (a) A silicon die sits inside a mold compound and
connects to the board through a 4 × 4 grid of solder balls. (b) The package is at the center
of a 16 × 16 mm board, and only the shaded quarter is modeled. (c) The corner ball, with the
thin layer where damage is measured shown in red.*

## The problem

When the temperature changes, the circuit board expands and shrinks more than six times as
much as the silicon die, and the solder balls between them are pushed sideways until they
crack. This project finds how much a board that expands less can reduce that damage.

## Main result

The expansion of the board has a strong effect on the corner joint. When the board's
coefficient of thermal expansion (CTE) is lowered from 18 to 14 ppm/°C, the damage per cycle
falls by 25%. When it is raised to 22 ppm/°C, the damage per cycle grows by 28%.

![Plastic work per cycle against board CTE, and the shear loops of the three cases](figures/cte_effect.png)

*(a) Damage per cycle in the corner joint, measured as plastic work, for the three boards.
(b) Shear stress against shear strain in the joint during cycle 3. Boards A, B and C have a
CTE of 14, 18 and 22 ppm/°C.*

## How the model was built

**Geometry.** The package, the board and the temperature are all symmetric, so one quarter
of the assembly gives the same answer as the whole and takes much less time to solve. The
quarter contains four complete solder balls, including the corner ball. The top 25 µm of
that ball is a separate body, because fatigue cracks usually start there.

<p>
  <img src="figures/model_closeup.png" width="49%" alt="Package and solder balls in ANSYS, with the 25 micron layer of the corner ball in green">
  <img src="figures/mesh_closeup.png" width="49%" alt="Mesh of the package and solder balls">
</p>

*Left: the package and solder balls in ANSYS, with the 25 µm layer in green. Right: the mesh,
which is finest in the corner ball.*

**Mesh.** The model has 65,537 nodes and 12,699 quadratic hexahedral elements. The elements
are smallest in the corner ball, where the damage is measured, and largest in the board,
which mainly has to expand and contract.

**Materials.** Solder creeps, which means it slowly deforms under load even at room
temperature. It follows the Anand viscoplastic model here, in which the rate of deformation
depends on both stress and temperature. This matters because an elastic solder
would spring back completely after every cycle and show no damage at all. The other
materials are linear elastic, and the board is given different expansion values along its
plane and through its thickness.

**Supports.** The two cut faces can slide along the symmetry planes but cannot cross them,
and one point under the center of the package is held in the vertical direction. Nothing else
is restrained, so all the stress in the model comes from the materials pulling on each other.

**Temperature.** The assembly goes through three cycles between -40 and 125 °C, the same
range as Condition G of the JEDEC test JESD22-A104. Each cycle has a 5 minute ramp up, a
30 minute hold at 125 °C, a 5 minute ramp down and a 30 minute hold at -40 °C. The holds are
modeled in real time because the solder keeps creeping while the temperature is constant.

![Temperature against time for the three cycles](figures/profile.png)

**Measuring damage.** The damage is reported as the plastic work per cycle, which is the
energy the solder absorbs as it deforms permanently. It is averaged over the volume of the
25 µm layer, because the value at a single element depends too much on the mesh. The
calculation is done by the APDL commands in
[`apdl/plastic_work.apdl`](apdl/plastic_work.apdl).

## Results

### What happens during a cycle

The model is free of stress at 125 °C, so the solder is loaded when it is cold. As the
temperature drops, the board shrinks more than the die and the stress in the corner ball
climbs to its peak of 89 MPa. During the cold hold the solder creeps and the stress relaxes to
71 MPa. When the assembly is heated again, the stress falls almost to zero.

![Shear stress and strain in the corner joint over three cycles](figures/joint_response.png)

*Shear in the corner joint for the baseline board. (a) Stress and strain over time. (b) The
same data plotted against each other. Points 1 to 4 mark the ends of the heating ramp, hot
hold, cooling ramp and cold hold in cycle 3.*

The loop in panel (b) does not close, because the strain that builds up in the cold half of
the cycle is not fully recovered in the hot half. The joint therefore shifts a little further
in every cycle.

The first cycle starts with a sudden drop from the stress-free temperature to -40 °C, which a
real package would not see, so it is left out of the comparison. After that the response
settles quickly, and the plastic work changes by less than 0.5% between cycles 2 and 3. All
the results below are from cycle 3.

### Where the stress is highest

![Equivalent stress in the four solder balls](figures/res_eqv_stress_solder_B.png)

*Equivalent stress in the solder at the end of the last cold hold, for the baseline board.*

The highest solder stress is at the top edge of the corner ball, next to the package. This
is the location expected to fail first, and it lies inside the 25 µm layer used to measure
the damage.

### How the board bends

![Vertical deformation of the board at the end of the last cold hold](figures/res_ydef_B.png)

*Vertical deformation at -40 °C, for the baseline board. The package is at the lower left.*

When it is cold, the board curls into a shallow bowl and its corners rise by 0.044 mm. The
package is too small to cause this. It comes from the thin solder mask on the top face, which
shrinks about five times as much as the board and pulls it upward.

### Comparing the three boards

| Board | CTE (ppm/°C) | Plastic work per cycle (MPa) | Relative to B | Shear strain added while cooling (%) | Peak solder stress (MPa) |
|---|---|---|---|---|---|
| A | 14 | 0.307 | 0.75 | 0.83 | 84.2 |
| B (baseline) | 18 | 0.411 | 1.00 | 1.06 | 89.0 |
| C | 22 | 0.527 | 1.28 | 1.30 | 93.4 |

The peak stress changes by only about 5% from one board to the next, while the plastic work
changes by 25 to 28%. This happens because creep limits how much stress the solder can carry,
so a larger mismatch shows up as extra deformation instead. Someone comparing the boards on
peak stress alone would conclude that the choice hardly matters.

Published fatigue models suggest that joint life is roughly inversely proportional to the
plastic work per cycle, so half the work would mean about twice the life. On that basis, board A would last about 1.3 times as long as the baseline and
board C about 0.8 times as long. These are rough comparisons and not predicted lifetimes.

## What the model does not cover
A board with lower expansion does have a small cost, because it bends slightly more: 0.046 mm
for board A against 0.044 mm for the baseline.

## Checking the model

No measurements were available for this package, so the baseline case was compared with hand
calculations.

| Quantity | Hand calculation | Model |
|---|---|---|
| Shear strain, corner joint | 1.15% | 1.06% while cooling, 1.17% including the cold hold |
| Rise of the board corner | 0.045 mm | 0.044 mm |
| Total movement of the board corner | 0.055 mm | 0.054 mm |

The shear strain estimate treats the package and the board as rigid and gives the average over
the height of the ball, while the model value is for the 25 µm layer only. It therefore
checks that the answer is the right size, not that it is exact. The rise of the corner comes
from Stoney's formula for a thin film on a thicker plate. The same formula also predicts that
the bending decreases as the board CTE goes up, which is what the model shows.

## What is in this repository

| Path | Contents |
|---|---|
| `geometry/bga_quarter.step` | The quarter model with 18 named bodies, ready to import into ANSYS |
| `apdl/plastic_work.apdl` | Commands that calculate the plastic work per cycle |
| `data/` | Results exported from ANSYS over time, and the plastic work for each board |
| `scripts/make_plots.py` | Rebuilds the plots from `data/` |
| `scripts/make_schematic.py` | Draws the schematic at the top of this page |
| `figures/` | All the images on this page, and the time histories of all three boards |

The plots can be rebuilt without ANSYS:

```bash
pip install -r requirements.txt
python scripts/make_plots.py
python scripts/make_schematic.py
```

The ANSYS project itself is several gigabytes, so it is not included.

## References

1. G. Gustafsson, I. Guven, V. Kradinov and E. Madenci, "Finite element modeling of BGA
   packages for life prediction," *Proc. 50th ECTC*, IEEE, 2000. The package configuration and
   material data come from this paper.
2. R. Darveaux, "Effect of simulation methodology on solder joint crack growth correlation,"
   *Proc. 50th ECTC*, IEEE, 2000. This is the basis for using plastic work to measure damage.
3. L. Anand, "Constitutive equations for hot-working of metals," *International Journal of
   Plasticity*, 1(3), 213-231, 1985.
4. JEDEC, *Temperature Cycling*, JESD22-A104.

## About

This was my final project for Fundamentals of Electronic Packaging (ME 5352), taught by Prof.
Dereje Agonafer at The University of Texas at Arlington in Fall 2026. The course provided the
problem statement. I am Alvi Ahmmed, a Ph.D. candidate in Mechanical Engineering at UT
Arlington, where I work on cooling electronics by boiling.
