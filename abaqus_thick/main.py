from imp import reload
import abaqus_scripting.loading
import abaqus_scripting.material
import abaqus_scripting.create_input_file
import abaqus_scripting.parts.part_factories

reload(abaqus_scripting.loading)
reload(abaqus_scripting.create_input_file)
reload(abaqus_scripting.material)
reload(abaqus_scripting.parts.part_factories)


def main():
    # Define dimensions of the vessel
    inner_radius = 50
    length = 100

    material = abaqus_scripting.material.PlyMaterial.T300_934()

    # Properties of the laminate
    orientations = [30, -30]
    # orientations = [55, -55, 30, -30]
    orientations += orientations[::-1]
    sections = 1
    ply_thickness = 0.5
    laminate = abaqus_scripting.material.Layup(
        [
            abaqus_scripting.material.Ply(material, orientation, ply_thickness)
            for orientation in orientations
        ],
    )
    if sections != 1:
        laminate = [laminate for _ in range(sections)]

    # Define the pressure for the vessel
    inner_pressure = 10
    extension_load = 50e3
    moment = 0
    initial_temperature = 0
    final_temperature = 0
    loading = abaqus_scripting.loading.Loading(
        inner_pressure,
        extension_load,
        moment,
        initial_temperature,
        final_temperature,
    )

    tube_type = abaqus_scripting.parts.part_factories.TubeTypes.SOLID

    abaqus_scripting.create_input_file.create_input_file(
        inner_radius, length, laminate, material, loading, tube_type
    )


if __name__ == "__main__":
    main()


# End
