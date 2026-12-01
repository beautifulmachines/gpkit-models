"tail boom flexibility"

from gpkit import Model, SignomialsEnabled, Var, guess
from numpy import pi


class TailBoomFlexibility(Model):
    """
    How tail boom bending reduces the horizontal tail's effectiveness, and the
    static margin the aircraft must still have. Signomial.
    """

    Fne = Var("-", "tail boom flexibility factor")
    deda = Var("-", "wing downwash derivative")
    SMcorr = Var("-", "corrected static margin", value=0.55)
    sph1 = Var("-", "flexibility helper variable 1")
    sph2 = Var("-", "flexibility helper variable 2")

    def setup(self, htail, hbending, wing):
        mh = htail.mh
        mw = wing.mw
        Vh = htail.Vh
        th = hbending.theta[-1]  # the boom's slope at the tail
        CLhmin = htail.CLhmin
        CLwmax = wing.planform.CLmax
        Sw = wing.planform.S
        bw = wing.planform.b
        lh = htail.lh
        CM = wing.planform.CM

        constraints = [
            self.Fne >= 1 + mh * th,
            self.sph1 * (mw * self.Fne / mh / Vh) + self.deda <= 1,
            self.sph2 <= Vh * CLhmin / CLwmax,
            self.deda >= mw * Sw / bw / 4 / pi / lh,
        ]

        with SignomialsEnabled():
            # first guess: an even split; the neutral point's distance aft of the
            # wing's ac and the forward trim limit's distance ahead of it are both
            # tail volume times an order-one ratio
            sm = guess({self.sph1: 0.5, self.sph2: 0.5})
            constraints.extend([sm >= self.SMcorr + CM / CLwmax])

        return constraints
