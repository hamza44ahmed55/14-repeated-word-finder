"""The words that are frequent in any text, so they are not a repeat worth showing.

Short, hand-checked lists. A caller can add their own with ``--ignore FILE``;
the built-in list only holds function words that carry no meaning on their own.
"""

ENGLISH = """
a an the and or but if then than that this these those there here of in on at to
for from by with without as is are was were be been being am do does did done
have has had having it its i you he she we they them him her us my your his
their our not no so such can could would should will shall may might must just
about into over under again very too also only more most some any each every
""".split()

ARABIC = """
في من على الى إلى عن مع هذا هذه ذلك تلك التي الذي الذين اللذين كان كانت يكون
تكون هو هي هم هن انا أنا انت أنت ان أن إن لا لم لن ما ماذا كيف متى اين أين كل
بعض غير بين قد لقد ثم او أو و ف ب ل ك كما لكن بل حتى إذا اذا عليه عليها فيه
فيها منه منها له لها به بها هناك هنا ايضا أيضا نحن انتم أنتم عند لدى
""".split()


def default_stopwords() -> list[str]:
    """The built-in list, with the alef forms already folded by the counter."""
    return ENGLISH + ARABIC
