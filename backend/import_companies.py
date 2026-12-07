"""Import an additional JSON file without hiding previously imported records."""
import argparse
import logging
from app import SessionLocal
from verification_sync import sync_source


def main():
    parser = argparse.ArgumentParser(description='Import companies from JSON into the database.')
    parser.add_argument('path', help='Path to a JSON file using the sample_companies.json format')
    parser.add_argument('--replace', action='store_true', help='Treat the file as a complete snapshot for the verification dashboard')
    args = parser.parse_args()
    with SessionLocal() as db:
        sync_source(db, args.path, replace=args.replace)
    logging.info('Company import completed.')


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    main()
