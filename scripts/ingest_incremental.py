import argparse
from telecom_fsm.ingestion import ingest

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch")
    print(ingest(parser.parse_args().batch))
