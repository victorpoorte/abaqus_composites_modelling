from src.material import PlyMaterial

def main():
    tank_length = 508
    tank_radius = 1.0
    transverse_extraction_location = 3.81
    number_of_load_introduction_points = 4
    load_introduction_angle = 0.5
    total_axial_load = 4445
    pressure = 0
    plies = [45, 0, 45]
    materials = PlyMaterial.kassapoglou()
    job_name = "Job-1"

    print("Done")

if __name__ == "__main__":
    main()

# End
    