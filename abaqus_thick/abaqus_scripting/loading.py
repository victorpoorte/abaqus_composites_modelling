"""
Loading

Module to create the loading instance for the finite element model.

Hydrogen Storage in Civil Aviation
Victor Poorte, 2023
"""


class Loading(object):
    def __init__(
        self,
        inner_pressure,
        extension_load,
        moment,
        initial_temperature,
        final_temperature,
        step_name="Loading",
    ):
        # type: (float, float, float, float, float, str) -> None
        """Class to define the loading of the pressure vessel.

        Args:
            inner_pressure (float): Inner pressure in the vessel.
            extension_load (float): Extension load of the vessel, this
            does not include the extension load due to pressure, as this
            is computed within the model.
            moment (float): Moment applied to the vessel.
            initial_temperature (float): Initial temperature of the vessel,
            note that the temperature difference is of importance.
            final_temperature (float): Final temperature of the vessel, note
            that the temperature difference is of importance.
            step_name (str, optional): Name of the step to be used in Abaqus.
            Defaults to "Loading".
        """
        self.pressure = inner_pressure
        self.extension_load = extension_load
        self.moment = moment
        self.initial_temperature = initial_temperature
        self.final_temperature = final_temperature
        self.step_name = step_name

    @property
    def pressure_name(self):
        # type: () -> str
        """Name of the applies pressure."""
        return "Pressure"

    @property
    def moment_name(self):
        # type: () -> str
        """Name of the applied moment."""
        return "Moment"

    @property
    def extension_name(self):
        # type: () -> str
        """Name of the applies extension load."""
        return "Extension"

    @property
    def initial_temperature_field_name(self):
        # type: () -> str
        """Name of the initial temperature field."""
        return "Initial-Temperature"

    @property
    def final_temperature_field_name(self):
        # type: () -> str
        """Name of the final applied temperature field."""
        return "Final-Temperature"


def main():
    pass


if __name__ == "__main__":
    main()


# End
