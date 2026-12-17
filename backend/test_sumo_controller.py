
from app.sumo_controller import SUMOController


def main():
    controller = SUMOController()

    try:
        initial = controller.start()
        print("SUMO connected:", initial)

        for step_number in range(10):
            snapshot = controller.step()

            print(
                f"Step {step_number + 1}: "
                f"time={snapshot['simulation_time']:.0f}s, "
                f"vehicles={snapshot['active_vehicles']}, "
                f"CO2={snapshot['step_co2_grams']:.4f}g, "
                f"total_CO2={snapshot['total_co2_grams']:.4f}g"
            )

        final = controller.get_snapshot()
        print("\nFinal snapshot:", final)

    finally:
        controller.close()
        print("\nSUMO connection closed.")


if __name__ == "__main__":
    main()
