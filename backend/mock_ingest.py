from ingestion.writer import clear_graph, write_all

def run_mock():
    print("Clearing graph...")
    clear_graph()

    sections = [
        {"number": 1, "title": "Watson Visits Holmes", "text": "...", "excerpt": "...", "line_start": 0, "line_end": 10},
        {"number": 2, "title": "The King of Bohemia", "text": "...", "excerpt": "...", "line_start": 10, "line_end": 20},
        {"number": 3, "title": "Holmes in Disguise", "text": "...", "excerpt": "...", "line_start": 20, "line_end": 30},
        {"number": 4, "title": "The Smoke Rocket", "text": "...", "excerpt": "...", "line_start": 30, "line_end": 40},
        {"number": 5, "title": "The Letter", "text": "...", "excerpt": "...", "line_start": 40, "line_end": 50},
    ]

    extractions = [
        {
            "section_number": 1,
            "entities": [
                {"name": "Sherlock Holmes", "type": "PERSON"},
                {"name": "Dr. Watson", "type": "PERSON"},
                {"name": "Baker Street", "type": "PLACE"}
            ],
            "relationships": [
                {"from": "Dr. Watson", "to": "Sherlock Holmes", "type": "VISITS", "description": "Watson drops by Baker Street"},
                {"from": "Sherlock Holmes", "to": "Baker Street", "type": "LIVES_AT", "description": "Holmes resides here"}
            ]
        },
        {
            "section_number": 2,
            "entities": [
                {"name": "Sherlock Holmes", "type": "PERSON"},
                {"name": "King of Bohemia", "type": "PERSON"},
                {"name": "Irene Adler", "type": "PERSON"}
            ],
            "relationships": [
                {"from": "King of Bohemia", "to": "Sherlock Holmes", "type": "HIRES", "description": "King asks Holmes for help"},
                {"from": "King of Bohemia", "to": "Irene Adler", "type": "FEARS", "description": "King fears she will ruin him"}
            ]
        },
        {
            "section_number": 3,
            "entities": [
                {"name": "Sherlock Holmes", "type": "PERSON"},
                {"name": "Irene Adler", "type": "PERSON"},
                {"name": "Briony Lodge", "type": "PLACE"}
            ],
            "relationships": [
                {"from": "Sherlock Holmes", "to": "Irene Adler", "type": "FOLLOWS", "description": "Holmes tracks her"},
                {"from": "Irene Adler", "to": "Briony Lodge", "type": "LIVES_AT", "description": "Her residence"}
            ]
        },
        {
            "section_number": 4,
            "entities": [
                {"name": "Sherlock Holmes", "type": "PERSON"},
                {"name": "Dr. Watson", "type": "PERSON"},
                {"name": "Irene Adler", "type": "PERSON"},
                {"name": "Smoke Rocket", "type": "OBJECT"}
            ],
            "relationships": [
                {"from": "Dr. Watson", "to": "Smoke Rocket", "type": "THROWS", "description": "Watson throws it via the window"},
                {"from": "Sherlock Holmes", "to": "Irene Adler", "type": "DECEIVES", "description": "Holmes tricks her to reveal the photo"}
            ]
        },
        {
            "section_number": 5,
            "entities": [
                {"name": "Sherlock Holmes", "type": "PERSON"},
                {"name": "Irene Adler", "type": "PERSON"},
                {"name": "King of Bohemia", "type": "PERSON"},
                {"name": "The Letter", "type": "OBJECT"}
            ],
            "relationships": [
                {"from": "Irene Adler", "to": "Sherlock Holmes", "type": "OUTSMARTS", "description": "She leaves him a letter"},
                {"from": "Irene Adler", "to": "The Letter", "type": "WRITES", "description": "Leaves it behind"},
                {"from": "Sherlock Holmes", "to": "King of Bohemia", "type": "FAILS", "description": "Cannot retrieve photo"}
            ]
        }
    ]

    print("Writing mock data to neo4j...")
    write_all(sections, extractions)
    print("Done!")

if __name__ == "__main__":
    run_mock()
