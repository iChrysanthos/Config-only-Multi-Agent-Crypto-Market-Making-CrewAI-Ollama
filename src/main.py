from dotenv import load_dotenv

from crew import SmokeTestCrew


def main() -> None:
    load_dotenv()
    result = SmokeTestCrew().crew().kickoff()
    print(result)


if __name__ == "__main__":
    main()
