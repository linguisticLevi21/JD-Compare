
from backend.services.suggestion_generator import (
    validate_experience_improvements,
)


original = [
    "Built REST APIs",
    "Worked with Python applications",
]

generated = [
    "Developed RESTful APIs",
    "Deployed REST APIs",
    "Optimized REST APIs for performance",
    "Worked with Python applications",
]

accepted, rejected = validate_experience_improvements(
    generated,
    original,
)

print("Accepted suggestions:")
for item in accepted:
    print("-", item)

print("\nRejected suggestions:")
for item in rejected:
    print("-", item)
