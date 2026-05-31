import asyncio
import json
from cryptography.fernet import Fernet
from mavsdk import System
from mavsdk.mission import MissionItem, MissionPlan
from mavsdk.telemetry import LandedState

SECRET_KEY = "123456"


async def main():

    drone = System()

    print("Connecting to drone...")

    await drone.connect(system_address="udpin://0.0.0.0:14540")

    async for state in drone.core.connection_state():

        if state.is_connected:

            print("Drone connected!")
            break

    key = input("Enter Secret Key: ")

    if key != SECRET_KEY:

        print("ACCESS DENIED")
        return

    print("ACCESS GRANTED")

    print("\n-- Getting Home Location")

    home = await anext(drone.telemetry.home())

    absolute_latitude = home.latitude_deg
    absolute_longitude = home.longitude_deg
    flying_alt = 10.0

    waypoints = [

        (
            absolute_latitude + 0.0003,
            absolute_longitude
        ),

        (
            absolute_latitude - 0.0002,
            absolute_longitude + 0.0002
        ),

        (
            absolute_latitude + 0.0001,
            absolute_longitude - 0.0003
        ),

        (
            absolute_latitude + 0.0001,
            absolute_longitude + 0.0003
        ),

        (
            absolute_latitude - 0.0002,
            absolute_longitude - 0.0002
        ),

        (
            absolute_latitude + 0.0003,
            absolute_longitude
        ),

        (
            absolute_latitude,
            absolute_longitude
        )
    ]

    mission_data = {

        "mission": "STAR_PATH",

        "altitude": flying_alt,

        "waypoints": waypoints
    }

    mission_json = json.dumps(
        mission_data,
        indent=4
    )

    cipher_key = Fernet.generate_key()

    cipher = Fernet(cipher_key)

    encrypted_data = cipher.encrypt(
        mission_json.encode()
    )

    print("\n===== ENCRYPTED MISSION =====\n")
    print(encrypted_data.decode())
    print()

    mission_items = []

    for lat, lon in waypoints:

        mission_items.append(

            MissionItem(
                lat,
                lon,
                flying_alt,
                10.0,
                True,

                float('nan'),
                float('nan'),

                MissionItem.CameraAction.NONE,

                float('nan'),
                float('nan'),
                float('nan'),
                float('nan'),
                float('nan'),

                MissionItem.VehicleAction.NONE
            )
        )

    mission_plan = MissionPlan(
        mission_items
    )

    print("Uploading mission...")

    await drone.mission.upload_mission(
        mission_plan
    )

    print("Arming...")

    await drone.action.arm()

    print("Starting mission...")

    await drone.mission.start_mission()

    last_progress = -1

    async for progress in drone.mission.mission_progress():

        if progress.current != last_progress:

            last_progress = progress.current

            print(
                f"\nMission progress: "
                f"{progress.current}/{progress.total}"
            )

            if (
                progress.current > 0 and
                progress.current <= len(mission_items)
            ):

                wp = mission_items[
                    progress.current - 1
                ]

                print()
                print(
                    f"WAYPOINT {progress.current}"
                )

                print(
                    f"LAT: {wp.latitude_deg:.7f}"
                )

                print(
                    f"LON: {wp.longitude_deg:.7f}"
                )

                print(
                    f"ALT: {wp.relative_altitude_m:.1f} m"
                )

        if (
            progress.total > 0 and
            progress.current == progress.total
        ):

            print(
                "\nMISSION COMPLETED"
            )

            break

    print(
        "\nDELETING ENCRYPTED DATA..."
    )

    encrypted_data = None

    print(
        "MISSION DATA DELETED"
    )

    print("\nLanding...")

    await drone.action.land()

    async for landed_state in drone.telemetry.landed_state():

        if landed_state == LandedState.ON_GROUND:

            print(
                "-- Drone is safely on the ground."
            )

            break

    print("\nTASK FINISHED")


if __name__ == "__main__":

    asyncio.run(main())
