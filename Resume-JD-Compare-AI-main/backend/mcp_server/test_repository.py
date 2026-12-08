
import uuid

from backend.repositories.candidate_repository import (
    save_candidate_profile,
    get_candidate_profile,
)

candidate_id = str(uuid.uuid4())

sample_profile = {
    "name": "Test Candidate",
    "skills": ["Python", "FastAPI", "LangChain"],
    "experience": [],
    "education": [],
    "projects": [],
}

# Test saving
save_candidate_profile(candidate_id, sample_profile)
print("PASS: Profile saved.")

# Test retrieval
retrieved = get_candidate_profile(candidate_id)
assert retrieved == sample_profile
print("PASS: Profile retrieved correctly.")

# Test invalid UUID rejection
try:
    get_candidate_profile("../../invalid")
    raise AssertionError("Invalid candidate ID was accepted.")
except ValueError:
    print("PASS: Invalid candidate ID rejected.")

print("\nAll repository tests passed!")
