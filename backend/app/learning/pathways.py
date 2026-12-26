"""Year-aware pathway assembly for every supported engineering branch."""

from app.learning.catalog import (
    BRANCH_CATALOG,
    BRANCH_TECHNICAL_TRACKS,
    COMMON_FOUNDATION,
    CROSS_BRANCH_ELECTIVES,
    YEAR_PATHWAYS,
)


def get_learning_pathway(branch_code: str, year_level: int) -> dict:
    """Return an explainable suggested pathway, not an imposed fixed syllabus.

    Institutions and learners can customize the sequence. Course authors should
    map these titles to reviewed modules, lessons, quizzes and practical work.
    """
    if branch_code not in BRANCH_CATALOG:
        raise ValueError(f"Unsupported branch_code: {branch_code}")
    if year_level not in YEAR_PATHWAYS:
        raise ValueError("year_level must be between 1 and 4")

    branch_courses = BRANCH_TECHNICAL_TRACKS[branch_code]
    if year_level == 1:
        focus = ["Programming Logic and Computational Thinking", "Python Programming",
                 "Mathematics for Computing and Engineering", "Digital Literacy"]
        technical = branch_courses[:2]
        practice = ["weekly logic quiz", "guided beginner practical", "communication activity"]
    elif year_level == 2:
        focus = ["Git, GitHub and Collaborative Development", "SQL and Data Handling"]
        technical = branch_courses[2:5]
        practice = ["topic quizzes", "laboratory assignment", "small branch problem"]
    elif year_level == 3:
        focus = ["Project Planning and Team Collaboration", "Technical Documentation"]
        technical = branch_courses[4:]
        practice = ["scenario-based assessment", "branch mini-project", "internship skill task"]
    else:
        focus = ["Resume and Portfolio Development", "Technical Interview Preparation",
                 "Quantitative and Logical Aptitude"]
        technical = branch_courses[-4:]
        practice = ["timed aptitude test", "capstone review", "mock technical interview"]

    return {
        "branch_code": branch_code,
        "branch_name": BRANCH_CATALOG[branch_code],
        "year_level": year_level,
        "stage": YEAR_PATHWAYS[year_level]["stage"],
        "common_foundation": COMMON_FOUNDATION,
        "focus_courses": list(dict.fromkeys(focus + technical)),
        "cross_branch_electives": CROSS_BRANCH_ELECTIVES,
        "weekly_practice": practice,
        "learning_outcomes": YEAR_PATHWAYS[year_level]["outcomes"],
        "requires_diagnostic": True,
        "customizable": True,
    }
