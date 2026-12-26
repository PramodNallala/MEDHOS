"""Seed-ready curriculum blueprint for all MEDHOS SkillMatrix branches.

These are curriculum tracks, not claims that lesson content has already been authored.
Course publishing should materialize reviewed content from this blueprint into the
learning_courses/course_modules/learning_lessons and assessment tables.
"""

BRANCH_CATALOG = {
    "CSE": "Computer Science and Engineering",
    "IT": "Information Technology",
    "ECE": "Electronics and Communication Engineering",
    "AIML": "Artificial Intelligence and Machine Learning",
    "DS": "Data Science",
    "CS": "Computer Science",
    "AIDS": "Artificial Intelligence and Data Science",
    "MECH": "Mechanical Engineering",
    "CIVIL": "Civil Engineering",
    "EEE": "Electrical and Electronics Engineering",
}

YEAR_PATHWAYS = {
    1: {
        "stage": "Foundation",
        "outcomes": ["programming fundamentals", "mathematics and logical reasoning",
                     "digital literacy", "communication and technical English",
                     "problem solving", "engineering fundamentals"],
        "assessment_focus": ["basic logic", "numerical aptitude", "learning habits"],
    },
    2: {
        "stage": "Core Skills",
        "outcomes": ["data structures or branch core concepts", "SQL and data handling",
                     "Git and collaboration", "technical writing", "domain laboratory skills"],
        "assessment_focus": ["concept checks", "application questions", "guided practical tasks"],
    },
    3: {
        "stage": "Specialization and Projects",
        "outcomes": ["branch specialization", "advanced tools", "team projects",
                     "internship readiness", "problem solving with real datasets or systems"],
        "assessment_focus": ["scenario-based quizzes", "project rubrics", "coding or lab challenges"],
    },
    4: {
        "stage": "Industry and Career Readiness",
        "outcomes": ["capstone delivery", "technical interview preparation",
                     "aptitude and reasoning", "resume and portfolio", "internship and placement readiness"],
        "assessment_focus": ["timed aptitude", "mock interviews", "advanced practical assessments"],
    },
}

COMMON_FOUNDATION = [
    "Programming Logic and Computational Thinking",
    "Python Programming",
    "C Programming Fundamentals",
    "Mathematics for Computing and Engineering",
    "Logical Reasoning and Quantitative Aptitude",
    "English Communication and Presentation Skills",
    "Git, GitHub and Collaborative Development",
    "Cybersecurity and Digital Safety",
    "Professional Ethics and Workplace Skills",
]

BRANCH_TECHNICAL_TRACKS = {
    "CSE": ["Data Structures and Algorithms", "Operating Systems", "DBMS and SQL",
            "Computer Networks", "Compiler Design", "Software Engineering",
            "Web Development", "Cloud Computing", "Cybersecurity"],
    "IT": ["Web Technologies", "Database Administration", "Computer Networks",
           "Cloud and DevOps", "Information Security", "Enterprise Systems",
           "Mobile Application Development", "Software Testing"],
    "ECE": ["Circuit Theory", "Electronic Devices", "Analog and Digital Electronics",
            "Signals and Systems", "Communication Systems", "Microprocessors",
            "Embedded C", "VLSI Design", "Internet of Things"],
    "AIML": ["Python for AI", "Linear Algebra and Probability", "Data Structures",
             "Machine Learning", "Deep Learning", "Natural Language Processing",
             "Computer Vision", "MLOps and Responsible AI"],
    "DS": ["Python for Data Science", "Statistics and Probability", "SQL",
           "Data Cleaning and Visualization", "Exploratory Data Analysis",
           "Machine Learning", "Big Data Analytics", "Data Storytelling"],
    "CS": ["Programming and Algorithms", "Discrete Mathematics", "DBMS",
           "Operating Systems", "Computer Architecture", "Networks",
           "Theory of Computation", "Software Engineering"],
    "AIDS": ["Python and Statistics", "Data Engineering", "Machine Learning",
             "Deep Learning", "Data Visualization", "NLP",
             "Responsible AI", "Applied Data Science Projects"],
    "MECH": ["Engineering Mechanics", "Manufacturing Processes", "Thermodynamics",
             "Fluid Mechanics", "Machine Design", "CAD and CAM",
             "Finite Element Analysis", "Industrial Automation and Robotics"],
    "CIVIL": ["Engineering Surveying", "Building Materials", "Structural Analysis",
              "Geotechnical Engineering", "Fluid Mechanics", "Transportation Engineering",
              "RCC and Steel Design", "AutoCAD and BIM", "Construction Planning"],
    "EEE": ["Electrical Circuits", "Electrical Machines", "Power Systems",
            "Control Systems", "Power Electronics", "Electrical Measurements",
            "Renewable Energy Systems", "PLC and Industrial Automation"],
}

CROSS_BRANCH_ELECTIVES = [
    "Internet of Things", "Robotics and Automation", "Embedded Systems",
    "Renewable Energy and Sustainability", "Cloud and Edge Computing",
    "AI for Engineers", "Data Analytics for Engineering",
]

SKILL_LEVELS = ("beginner", "developing", "intermediate", "advanced", "industry_ready")

ADAPTIVE_PLACEMENT_RULES = {
    "diagnostic_required": True,
    "mastery_threshold_percent": 75,
    "remediation_below_percent": 50,
    "recommendation_inputs": [
        "branch_code", "year_level", "diagnostic_score", "skill_progress",
        "course_history", "quiz_attempts", "assignment_performance",
        "career_goal",
    ],
    "safety_rule": "Never infer a student's ability from branch or year alone; use diagnostic evidence and allow learner choice.",
}
