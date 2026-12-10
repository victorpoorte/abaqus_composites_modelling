"""
Tubes

This module defines the basis for the tubes to be created in Abaqus. The focus
lies on naming conventions used to define sets.

Hydrogen Storage for Civil Aviation
Victor Poorte, 2023
"""

import abaqus_sets


TUBE_NAME = "Tube"


class TubeSets(object):
    CONNECTOR = abaqus_sets.NAMING_CONVENTION_CONNECTOR
    END_CAP = "EndCap"
    CIRCUMFERENTIAL_ELEMENT = "Extract-Circum-El"
    INNER = "Inner"
    OUTER = "Outer"
    UPPER = "Upper"
    LOWER = "Lower"
    SYM = "Sym"

    SYM_Z = CONNECTOR.join([SYM, "Z"])
    SYM_Y = CONNECTOR.join([SYM, "Y"])
    SYM_Z_UPPER = CONNECTOR.join([SYM_Z, UPPER])
    SYM_Z_LOWER = CONNECTOR.join([SYM_Z, LOWER])

    SYM_Z_UPPER_INNER = CONNECTOR.join([SYM_Z_UPPER, INNER])
    SYM_Z_UPPER_OUTER = CONNECTOR.join([SYM_Z_UPPER, OUTER])
    SYM_Z_LOWER_INNER = CONNECTOR.join([SYM_Z_LOWER, INNER])
    SYM_Z_LOWER_OUTER = CONNECTOR.join([SYM_Z_LOWER, OUTER])
    SYM_Y_OUTER = CONNECTOR.join([SYM_Y, OUTER])
    SYM_Y_INNER = CONNECTOR.join([SYM_Y, INNER])
    END_CAP_OUTER = CONNECTOR.join([END_CAP, OUTER])
    END_CAP_INNER = CONNECTOR.join([END_CAP, INNER])

    PIN_IN_SYMMETRY = "Lower-Pin"


def main():
    pass


if __name__ == "__main__":
    main()


# End
