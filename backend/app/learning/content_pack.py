"""Small faculty-reviewable SkillMatrix starter curriculum, not a full syllabus."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Option:
    text: str
    correct: bool
@dataclass(frozen=True)
class Question:
    prompt: str
    explanation: str
    options: tuple[Option, ...]
@dataclass(frozen=True)
class Lesson:
    title: str
    minutes: int
    markdown: str
    questions: tuple[Question, ...]
@dataclass(frozen=True)
class Module:
    title: str
    lessons: tuple[Lesson, ...]
@dataclass(frozen=True)
class Course:
    slug: str
    title: str
    branch_codes: tuple[str, ...]
    year_levels: tuple[int, ...]
    difficulty: str
    modules: tuple[Module, ...]

ALL_BRANCHES = ("CSE", "IT", "ECE", "AIML", "DS", "CS", "AIDS", "MECH", "CIVIL", "EEE")
STARTER_COURSES = (
 Course("engineering-computational-thinking", "Computational Thinking for Engineers",
  ALL_BRANCHES, (1,), "beginner", (Module("Problem Solving Foundations", (
   Lesson("Decomposition and pattern recognition", 20,
    """## Learning outcomes
- Break a large engineering problem into smaller tasks.
- Recognize repeated structures and reusable solutions.

## Core idea
Decomposition splits a complex task into manageable parts. Pattern recognition
finds similarities between problems so known solutions can be adapted.

## Practice
For a college bus-pass system, identify registration, eligibility, payment,
pass generation and renewal as separate responsibilities.""",
    (Question("Which action best demonstrates decomposition?",
     "Decomposition divides a complex task into smaller tasks.",
     (Option("Split a bus-pass system into registration, payment and renewal", True),
      Option("Write the whole system as one huge function", False),
      Option("Choose colours before understanding requirements", False),
      Option("Skip testing", False))),),
   ),
   Lesson("Algorithms and step-by-step logic", 20,
    """## Learning outcomes
- Define an algorithm.
- Trace a simple decision.

## Core idea
An algorithm is a finite sequence of clear steps that transforms input into
output. To find the larger of A and B: read both; if A is greater display A;
otherwise display B.""",
    (Question("Which is an essential property of an algorithm?",
     "An algorithm must be finite and unambiguous.",
     (Option("Infinite repetition", False), Option("Finite, clear steps", True),
      Option("A graphical interface", False), Option("A database", False))),),
   ),
  ))),)),
 Course("python-programming-foundations", "Python Programming Foundations",
  ("CSE", "IT", "AIML", "DS", "CS", "AIDS"), (1, 2), "beginner",
  (Module("Python Essentials", (
   Lesson("Variables, types and input", 25,
    """## Learning outcomes
- Store values in variables.
- Distinguish integers, floating-point values and strings.

## Core idea
Python uses int for whole numbers, float for decimal numbers and str for text.
The input function returns text; convert it before numeric calculations.""",
    (Question("What type does Python input() return by default?",
     "input() returns a string.",
     (Option("int", False), Option("float", False), Option("str", True),
      Option("bool", False))),),
   ),
   Lesson("Conditions and loops", 25,
    """## Learning outcomes
- Use if/else for decisions.
- Explain iteration over a list.

## Core idea
Conditions select a path. Loops repeat a block of code. A for loop can visit
each item in a list.""",
    (Question("Which construct iterates over each item in a list?",
     "A for loop iterates over an iterable.",
     (Option("for", True), Option("class", False), Option("import", False),
      Option("return", False))),),
   ),
  ))),)),
 Course("digital-electronics-foundations", "Digital Logic Foundations",
  ("ECE", "EEE"), (1, 2), "beginner", (Module("Boolean Logic", (
   Lesson("Logic gates and truth tables", 25,
    """## Learning outcomes
- Describe AND, OR and NOT gates.
- Evaluate a two-input AND gate.

## Core idea
An AND gate outputs 1 only when every input is 1. An OR gate outputs 1 when
at least one input is 1. A NOT gate reverses its input.

## AND truth table
| A | B | Output |
|---|---|---|
| 0 | 0 | 0 |
| 0 | 1 | 0 |
| 1 | 0 | 0 |
| 1 | 1 | 1 |""",
    (Question("For an AND gate, what is output when A=1 and B=0?",
     "Both inputs must be 1 for an AND gate to output 1.",
     (Option("0", True), Option("1", False), Option("A", False),
      Option("Undefined", False))),),
   ),
  ))),)),
)
