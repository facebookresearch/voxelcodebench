import json
import random
import yaml
from pathlib import Path

random.seed(42)

def get_article(word):
    """Return 'an' if word starts with a vowel sound, 'a' otherwise.

    This handles most common cases including:
    - Words starting with vowels (a, e, i, o, u)
    - Special cases like 'hour', 'honest' (silent h)
    - Acronyms starting with vowel sounds (USB, LED with 'el' sound)
    """
    if not word:
        return 'a'

    word_lower = word.lower().strip()

    # Words starting with silent 'h' or vowel-sounding 'h'
    silent_h_words = ['hour', 'honest', 'honor', 'honour', 'heir']
    for h_word in silent_h_words:
        if word_lower.startswith(h_word):
            return 'an'

    # Acronyms that sound like they start with a vowel
    # (e.g., "LED" sounds like "el-ee-dee", "SUV" sounds like "ess-you-vee")
    vowel_sound_acronyms = ['led', 'suv', 'lcd', 'mri', 'fbi', 'html', 'sql']
    if word_lower in vowel_sound_acronyms:
        return 'an'

    # Standard vowel check
    vowels = 'aeiouAEIOU'
    if word_lower[0] in vowels:
        # Exception: words starting with 'u' that sound like 'yu' (e.g., "unicycle", "USB")
        if word_lower[0] == 'u':
            # Words like "umbrella", "under" use 'an'
            # Words like "unicycle", "uniform", "USB" use 'a'
            yu_sound_prefixes = ['uni', 'usb', 'use', 'user', 'usual']
            for prefix in yu_sound_prefixes:
                if word_lower.startswith(prefix):
                    return 'a'
        return 'an'

    return 'a'


def with_article(phrase):
    """Add the correct article (a/an) before a phrase based on its first word."""
    if not phrase:
        return phrase
    first_word = phrase.split()[0]
    article = get_article(first_word)
    return f"{article} {phrase}"

def load_config():
    """Load configuration from config.yaml"""
    config_path = Path(__file__).parent.parent / "config.yaml"
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)

def normalise(val1, val2):
    return 40 * random.randint(val1, val2)

def generate_all_tasks():
    """Generate comprehensive VoxelCodeBench tasks with all categories as subcategories"""
    tasks = []

    # Load colors from config file
    config = load_config()

    # Color and material options (use one OR the other, not both)
    colors = config.get('colors', ['Blue', 'White', 'Red', 'Chartreuse', 'Orange', 'Rose', 'Teal', 'Black'])
    materials = config.get('material_names', [None, 'Gravel', 'Gold', 'Copper', 'Muddy Leaves', 'Wooden Floor', 'Bark', 'Black Metal', 'Metallic Blue', 'Grass', 'Ice', 'Pavement', 'Stone 1', 'Stone 2', 'Stone 3', 'Grey Tile', 'Red Tile', 'Green Tile', 'Wall 1', 'Brick', 'Wall 3', 'Wooden Floor 1', 'Sand', 'Glass'])

    # Shapes organized by difficulty level
    # Easy: Simple primitives that are straightforward to generate
    # Medium: Shapes requiring more parameters or moderate complexity
    # Hard: Complex shapes requiring advanced geometry or multiple operations
    shapes_by_difficulty = {
        "easy": [
            # Basic primitives - single parameter or simple geometry
            "sphere", "cube", "cylinder", "plane", "disc", "ring",
            "cuboid", "cone", "pyramid", "wedge", "slab", "beam",
        ],
        "medium": [
            # Shapes requiring multiple parameters or moderate complexity
            "ellipsoid", "capsule", "torus", "pipe", "prism", "column",
            "pillar", "dome", "arch", "frustum", "hemisphere",
            "triangular prism", "hexagonal prism", "pentagonal prism",
            # Platonic solids (require specific vertex calculations)
            "tetrahedron", "octahedron",
        ],
        "hard": [
            # Complex shapes requiring advanced geometry
            "hollow cylinder", "dodecahedron", "icosahedron",
            "paraboloid", "hyperboloid", "helix", "spring",
            # Compound shapes (require boolean operations or multiple primitives)
            "cross", "star", "arrow", "heart", "crescent",
            # Architectural elements with complex geometry
            "staircase", "mobius strip", "klein bottle", "trefoil knot",
        ]
    }

    # Flatten for backward compatibility where needed
    basic_shapes = shapes_by_difficulty["easy"] + shapes_by_difficulty["medium"] + shapes_by_difficulty["hard"]

    def get_shape_difficulty(shape):
        """Get the difficulty level of a shape"""
        for difficulty, shapes in shapes_by_difficulty.items():
            if shape in shapes:
                return difficulty
        return "medium"  # Default fallback

    # ========================================
    # SYMBOLIC REASONING (309 tasks)
    # Basic API comprehension, coordinate mapping, primitive placement
    # ========================================

    # 1. SYMBOLIC: Discrete Placement (50 tasks)
    for i in range(50):
        # Randomly choose color OR material
        use_color = random.choice([True, False])

        if i < 20:  # Easy: single easy shape
            # Sample a random position
            x, y, z = normalise(-20, 20), normalise(-20, 20), normalise(0, 20)

            # Select an easy shape for easy tasks
            shape = random.choice(shapes_by_difficulty["easy"])

            if use_color:
                color = random.choice(colors)
                prompt = f"Place {with_article(f'{color} {shape}')} at position ({x}, {y}, {z})."
            else:
                material = random.choice(materials)
                if material is not None:
                    prompt = f"Place {with_article(shape)} with {material} material at position ({x}, {y}, {z})."
                else:
                    prompt = f"Place {with_article(shape)} at position ({x}, {y}, {z})."

            tasks.append({
                "id": f"symbolic_discrete_{i+1}",
                "category": "symbolic_reasoning",
                "subcategory": "discrete_placement",
                "difficulty": "easy",
                "prompt": prompt
            })
        elif i < 35:  # Medium: 2-3 shapes with medium difficulty shapes
            num_shapes = random.randint(2, 3)
            shape_specs = []
            # Use easy or medium shapes for medium tasks
            medium_shapes_pool = shapes_by_difficulty["easy"] + shapes_by_difficulty["medium"]
            for _ in range(num_shapes):
                x, y, z = normalise(-15, 15), normalise(-15, 15), normalise(0, 15)
                shape = random.choice(medium_shapes_pool)
                if use_color:
                    color = random.choice(colors)
                    shape_specs.append(f"{with_article(f'{color} {shape}')} at ({x}, {y}, {z})")
                else:
                    material = random.choice(materials)
                    if material is not None:
                        shape_specs.append(f"{with_article(f'{material} {shape}')} at ({x}, {y}, {z})")
                    else:
                        shape_specs.append(f"{with_article(shape)} at ({x}, {y}, {z})")

            tasks.append({
                "id": f"symbolic_discrete_{i+1}",
                "category": "symbolic_reasoning",
                "subcategory": "discrete_placement",
                "difficulty": "medium",
                "prompt": f"Place {', '.join(shape_specs[:-1])}, and {shape_specs[-1]}."
            })
        else:  # Hard: 4-5 shapes with hard difficulty shapes or complex arrangements
            num_shapes = random.randint(4, 10)
            base_x, base_y, base_z = normalise(-10, 10), normalise(-10, 10), normalise(0, 10)
            direction = random.choice(["X", "Y", "Z"])
            # Use any shape including hard ones for hard tasks
            shape = random.choice(shapes_by_difficulty["hard"])

            if use_color:
                color = random.choice(colors)
                prompt = f"Create a line of {num_shapes} {color} {shape}s starting at position ({base_x}, {base_y}, {base_z}) extending along the positive {direction}-axis."
            else:
                material = random.choice(materials)
                if material is not None:
                    prompt = f"Create a line of {num_shapes} {shape}s with {material} material starting at position ({base_x}, {base_y}, {base_z}) extending along the positive {direction}-axis."
                else:
                    prompt = f"Create a line of {num_shapes} {shape}s starting at position ({base_x}, {base_y}, {base_z}) extending along the positive {direction}-axis."

            tasks.append({
                "id": f"symbolic_discrete_{i+1}",
                "category": "symbolic_reasoning",
                "subcategory": "discrete_placement",
                "difficulty": "hard",
                "prompt": prompt
            })

    # 2. SYMBOLIC: Pattern Reconstruction (30 tasks)
    # Organized by difficulty with parametric variations

    patterns_by_difficulty = {
        "easy": [
            # Basic 2D grids and lines
            ("{n}x{n} grid of cubes", {"n": (3, 5)}),
            ("horizontal line of {n} cubes along X-axis", {"n": (5, 10)}),
            ("vertical line of {n} cubes along Z-axis", {"n": (5, 10)}),
            ("diagonal line of {n} cubes from origin", {"n": (5, 8)}),
            ("plus sign (+) with arm length {n}", {"n": (3, 6)}),
            ("square outline {n}x{n}", {"n": (4, 8)}),
            # Simple letters (straight lines only)
            ("letter I (vertical line of {n} cubes)", {"n": (5, 8)}),
            ("letter L shape", {}),
            ("letter T shape", {}),
            ("letter V shape", {}),
            # Simple numbers
            ("number 1 (vertical line)", {}),
            ("number 7 shape", {}),
        ],
        "medium": [
            # More complex 2D patterns
            ("{n}x{n} checkerboard pattern", {"n": (4, 8)}),
            ("cross (X) pattern with arm length {n}", {"n": (3, 6)}),
            ("diamond/rhombus outline with diagonal {n}", {"n": (5, 9)}),
            ("triangle outline with base {n}", {"n": (5, 9)}),
            ("filled triangle with base {n}", {"n": (5, 7)}),
            ("circle outline with radius {n}", {"n": (4, 8)}),
            ("filled circle with radius {n}", {"n": (3, 6)}),
            ("ring/donut with outer radius {n} and inner radius {m}", {"n": (5, 8), "m": (2, 3)}),
            # Symmetric patterns
            ("symmetric butterfly pattern", {}),
            ("radial pattern with {n} arms", {"n": (4, 8)}),
            # Medium letters (with curves/diagonals)
            ("letter A shape", {}),
            ("letter E shape", {}),
            ("letter F shape", {}),
            ("letter H shape", {}),
            ("letter K shape", {}),
            ("letter M shape with height {n}", {"n": (5, 8)}),
            ("letter N shape", {}),
            ("letter U shape", {}),
            ("letter W shape", {}),
            ("letter X shape", {}),
            ("letter Y shape", {}),
            ("letter Z shape", {}),
            # Medium numbers
            ("number 0 (rectangle outline)", {}),
            ("number 4 shape", {}),
            ("number 6 shape", {}),
            ("number 9 shape", {}),
            # Simple 3D patterns
            ("vertical tower of {n} stacked cubes", {"n": (4, 8)}),
            ("L-shaped wall", {}),
            ("T-shaped junction", {}),
        ],
        "hard": [
            # Complex 2D patterns
            ("{n}x{n}x{n} cube outline (edges only)", {"n": (3, 5)}),
            ("{n}x{n}x{n} filled cube", {"n": (3, 4)}),
            ("hollow cube {n}x{n}x{n} (faces only)", {"n": (4, 6)}),
            ("3D cross/plus extending in all 6 directions", {}),
            ("pyramid with {n} layers", {"n": (4, 7)}),
            ("inverted pyramid with {n} layers", {"n": (4, 6)}),
            ("staircase with {n} steps", {"n": (5, 10)}),
            ("spiral staircase with {n} steps", {"n": (8, 16)}),
            # Mathematical patterns
            ("Fibonacci spiral approximation", {}),
            ("sine wave pattern with {n} periods", {"n": (2, 4)}),
            ("helix with {n} rotations", {"n": (2, 5)}),
            ("double helix (DNA-like) with {n} pairs", {"n": (5, 10)}),
            # Complex letters
            ("letter B shape (with curves)", {}),
            ("letter D shape", {}),
            ("letter G shape", {}),
            ("letter O shape (circular)", {}),
            ("letter P shape", {}),
            ("letter Q shape", {}),
            ("letter R shape", {}),
            ("letter S shape (curved)", {}),
            # Complex numbers
            ("number 2 shape (curved)", {}),
            ("number 3 shape", {}),
            ("number 5 shape", {}),
            ("number 8 shape (figure-eight)", {}),
            # Architectural patterns
            ("arch with {n} cube span", {"n": (5, 9)}),
            ("dome with radius {n}", {"n": (4, 7)}),
            ("colonnade with {n} columns", {"n": (3, 6)}),
            ("crenellated wall (castle battlement) with {n} merlons", {"n": (4, 8)}),
            # Tessellations and fractals
            ("Sierpinski triangle level {n}", {"n": (2, 4)}),
            ("checkerboard pyramid with {n} layers", {"n": (3, 5)}),
            ("cube maze {n}x{n}", {"n": (5, 9)}),
        ]
    }

    for i in range(49):
        # Distribute tasks across difficulties: 17 easy, 19 medium, 13 hard
        if i < 17:
            difficulty = "easy"
        elif i < 36:
            difficulty = "medium"
        else:
            difficulty = "hard"

        pattern_template, params_ranges = random.choice(patterns_by_difficulty[difficulty])

        # Generate parameters if needed
        params = {}
        for param_name, param_range in params_ranges.items():
            if isinstance(param_range, tuple):
                params[param_name] = random.randint(param_range[0], param_range[1])
            else:
                params[param_name] = param_range

        # Format the pattern description with parameters
        pattern_desc = pattern_template.format(**params) if params else pattern_template

        use_color = random.choice([True, False])
        y_pos = normalise(-5, 5)

        if use_color:
            color = random.choice(colors)
            prompt = f"Create {with_article(f'{color} {pattern_desc}')} at Y={y_pos}."
        else:
            material = random.choice(materials)
            if material is not None:
                prompt = f"Create {with_article(pattern_desc)} using {material} at Y={y_pos}."
            else:
                prompt = f"Create {with_article(pattern_desc)} at Y={y_pos}."

        tasks.append({
            "id": f"symbolic_pattern_{i+1}",
            "category": "symbolic_reasoning",
            "subcategory": "pattern_reconstruction",
            "difficulty": difficulty,
            "prompt": prompt
        })

    # 3. SYMBOLIC: Single 3D Object Shape (75 tasks)
    # Testing understanding of individual geometric primitives with attributes
    # Align task difficulty with shape difficulty
    for i in range(75):
        # Select shape based on task difficulty distribution
        if i < 30:  # 40% easy tasks - use easy shapes
            shape = random.choice(shapes_by_difficulty["easy"])
            task_difficulty = "easy"
        elif i < 56:  # 35% medium tasks - use medium shapes
            shape = random.choice(shapes_by_difficulty["medium"])
            task_difficulty = "medium"
        else:  # 25% hard tasks - use hard shapes
            shape = random.choice(shapes_by_difficulty["hard"])
            task_difficulty = "hard"

        use_color = random.choice([True, False])
        x, y, z = normalise(-15, 15), normalise(-15, 15), normalise(0, 15)
        rotation_axis = random.choice(['x', 'y', 'z'])
        rotation_angle = random.choice([0, 45, 90, 135, 180])

        # Get color or material - handle them differently for proper sentence structure
        if use_color:
            color = random.choice(colors)
            material = None
        else:
            color = None
            material = random.choice(materials)

        # Helper function to build prompt with proper word order
        def build_prompt(shape_desc, params_str, position_str, rotation_str=""):
            if color:
                base = f"Create {with_article(f'{color} {shape_desc}')}, {params_str}, {position_str}"
            elif material:
                base = f"Create {with_article(shape_desc)} with {material} material, {params_str}, {position_str}"
            else:
                base = f"Create {with_article(shape_desc)}, {params_str}, {position_str}"
            if rotation_str:
                return base + ", " + rotation_str + "."
            return base + "."

        # Generate prompts based on shape type
        if shape in ["sphere", "disc", "ring"]:
            radius = normalise(2, 10)
            if rotation_angle == 0:
                prompt = build_prompt(shape, f"radius {radius}", f"centered at position ({x}, {y}, {z})")
            else:
                prompt = build_prompt(shape, f"radius {radius}", f"centered at position ({x}, {y}, {z})", f"rotated {rotation_angle} degrees around the {rotation_axis}-axis")
        elif shape in ["cube", "slab", "beam", "wedge"]:
            size = normalise(2, 15)
            if rotation_angle == 0:
                prompt = build_prompt(shape, f"side length {size}", f"centered at position ({x}, {y}, {z})")
            else:
                prompt = build_prompt(shape, f"side length {size}", f"at position ({x}, {y}, {z})", f"rotated {rotation_angle}° around {rotation_axis}-axis")
        elif shape in ["cylinder", "cone", "pipe", "column", "pillar"]:
            radius = normalise(2, 8)
            height = normalise(3, 15)
            prompt = build_prompt(shape, f"radius {radius}, height {height}", f"at position ({x}, {y}, {z})")
        elif shape in ["ellipsoid", "capsule"]:
            radius_x = normalise(2, 8)
            radius_y = normalise(2, 8)
            radius_z = normalise(3, 12)
            prompt = build_prompt(shape, f"with dimensions ({radius_x}, {radius_y}, {radius_z})", f"at position ({x}, {y}, {z})")
        elif shape in ["torus", "hollowcylinder"]:
            major_r = normalise(5, 12)
            minor_r = normalise(1, 4)
            prompt = build_prompt(shape, f"major radius {major_r}, minor radius {minor_r}", f"at position ({x}, {y}, {z})")
        elif shape in ["pyramid", "cone", "frustum"]:
            base = normalise(4, 12)
            height = normalise(4, 15)
            prompt = build_prompt(shape, f"base size {base}, height {height}", f"at position ({x}, {y}, {z})")
        elif shape in ["prism", "triangular prism", "hexagonal prism", "pentagonal prism"]:
            base = normalise(3, 10)
            height = normalise(5, 15)
            prompt = build_prompt(shape, f"base size {base}, height {height}", f"at position ({x}, {y}, {z})")
        elif shape in ["tetrahedron", "octahedron", "dodecahedron", "icosahedron"]:
            size = normalise(4, 12)
            prompt = build_prompt(f"{shape} (Platonic solid)", f"edge length {size}", f"at position ({x}, {y}, {z})")
        elif shape in ["dome", "hemisphere", "arch"]:
            radius = normalise(5, 15)
            prompt = build_prompt(shape, f"radius {radius}", f"at position ({x}, {y}, {z})")
        elif shape in ["helix", "spring"]:
            radius = normalise(3, 8)
            height = normalise(10, 25)
            turns = random.randint(3, 8)
            prompt = build_prompt(shape, f"radius {radius}, height {height}, with {turns} complete turns", f"at position ({x}, {y}, {z})")
        elif shape in ["cross", "star", "arrow", "heart", "crescent"]:
            size = normalise(5, 15)
            prompt = build_prompt(f"{shape} shape", f"size {size}", f"at position ({x}, {y}, {z})")
        elif shape in ["paraboloid", "hyperboloid"]:
            radius = normalise(5, 12)
            height = normalise(8, 20)
            prompt = build_prompt(shape, f"base radius {radius}, height {height}", f"at position ({x}, {y}, {z})")
        elif shape in ["staircase"]:
            steps = random.randint(5, 12)
            step_height = normalise(1, 3)
            prompt = build_prompt(shape, f"{steps} steps, step height {step_height}", f"at position ({x}, {y}, {z})")
        elif shape in ["mobius strip", "klein bottle", "trefoil knot"]:
            size = normalise(8, 15)
            prompt = build_prompt(shape, f"size {size}", f"at position ({x}, {y}, {z})")
        else:
            size = normalise(3, 12)
            prompt = build_prompt(shape, f"size {size}", f"at position ({x}, {y}, {z})")

        tasks.append({
            "id": f"symbolic_single_shape_{i+1}",
            "category": "symbolic_reasoning",
            "subcategory": "single_3d_object_shape",
            "shape": shape,
            "difficulty": task_difficulty,
            "prompt": prompt
        })

    # 4. SYMBOLIC: Multiple 3D Object Shapes (75 tasks)
    # Understanding multiple shapes together
    # Use difficulty-appropriate shapes based on task complexity

    for i in range(75):
        num_objects = random.randint(2, 4)
        use_color = random.choice([True, False])

        if i < 30:  # Easy: simple shapes, just listing objects
            # Use easy shapes for easy tasks
            selected_shapes = random.sample(shapes_by_difficulty["easy"], min(num_objects, len(shapes_by_difficulty["easy"])))
            shape_specs = []
            for shape in selected_shapes:
                size = normalise(3, 10)
                x = normalise(-20, 20)
                y = normalise(-10, 10)
                z = normalise(0, 20)

                if use_color:
                    attr = random.choice(colors)
                    shape_specs.append(f"{with_article(f'{attr} {shape}')} (size {size}) at ({x}, {y}, {z})")
                else:
                    attr = random.choice(materials)
                    if attr is not None:
                        shape_specs.append(f"{with_article(f'{attr} {shape}')} (size {size}) at ({x}, {y}, {z})")
                    else:
                        shape_specs.append(f"{with_article(shape)} (size {size}) at ({x}, {y}, {z})")

            prompt = f"Create {', '.join(shape_specs[:-1])}, and {shape_specs[-1]}."
            difficulty = "easy"
        elif i < 55:  # Medium: mix of easy/medium shapes with relationships
            # Use easy and medium shapes for medium tasks
            medium_pool = shapes_by_difficulty["easy"] + shapes_by_difficulty["medium"]
            selected_shapes = random.sample(medium_pool, min(num_objects, len(medium_pool)))
            base_shape = selected_shapes[0]
            other_shape = random.choice(selected_shapes[1:]) if len(selected_shapes) > 1 else selected_shapes[0]
            arrangements = ["next to", "on top of", "beside", "in front of"]
            arrangement = random.choice(arrangements)

            if use_color:
                base_attr = random.choice(colors)
                other_attr = random.choice(colors)
                prompt = f"Create {with_article(f'{base_attr} {base_shape}')} at the origin, then place {num_objects-1} {other_attr} {other_shape}s {arrangement} it."
            else:
                base_attr = random.choice([m for m in materials if m is not None])
                other_attr = random.choice([m for m in materials if m is not None])
                prompt = f"Create {with_article(f'{base_attr} {base_shape}')} at the origin, then place {num_objects-1} {other_attr} {other_shape}s {arrangement} it."

            difficulty = "medium"
        else:  # Hard: complex shapes with complex relationships
            # Use all shapes including hard ones for hard tasks
            hard_pool = shapes_by_difficulty["medium"] + shapes_by_difficulty["hard"]
            selected_shapes = random.sample(hard_pool, min(num_objects, len(hard_pool)))
            base_shape = selected_shapes[0]
            other_shape = random.choice(selected_shapes[1:]) if len(selected_shapes) > 1 else selected_shapes[0]
            arrangements = ["around", "orbiting", "in a spiral pattern around", "in a circular arrangement around"]
            arrangement = random.choice(arrangements)

            if use_color:
                base_attr = random.choice(colors)
                other_attr = random.choice(colors)
                prompt = f"Create {with_article(f'{base_attr} {base_shape}')} at the origin, then place {num_objects-1} {other_attr} {other_shape}s {arrangement} it with precise spacing."
            else:
                base_attr = random.choice([m for m in materials if m is not None])
                other_attr = random.choice([m for m in materials if m is not None])
                prompt = f"Create {with_article(f'{base_attr} {base_shape}')} at the origin, then place {num_objects-1} {other_attr} {other_shape}s {arrangement} it with precise spacing."

            difficulty = "hard"

        tasks.append({
            "id": f"symbolic_multiple_shapes_{i+1}",
            "category": "symbolic_reasoning",
            "subcategory": "multiple_3d_object_shapes",
            "difficulty": difficulty,
            "prompt": prompt
        })

    # 5. SYMBOLIC: Simple Spatial Arrangements (60 tasks)
    # Use difficulty-appropriate shapes for arrangements
    arrangement_templates_easy = [
        ("Two {shape1}s positioned {dist} units apart along the {axis}-axis", 2),
        ("Three {shape1}s in a horizontal line along the {axis}-axis, spaced {dist} units apart", 3),
        ("A vertical stack of {n} {shape1}s starting at the origin", None),
    ]

    arrangement_templates_medium = [
        ("Four {shape1}s in a square formation with side length {dist}", 4),
        ("Five {shape1}s in a circular arrangement with radius {dist} at Y=0", 5),
        ("Three {shape1}s forming an equilateral triangle with side length {dist}", 3),
        ("{n} {shape1}s arranged in a grid pattern at Y=0", None),
    ]

    arrangement_templates_hard = [
        ("Six {shape1}s arranged in a hexagon with radius {dist}", 6),
        ("Eight {shape1}s arranged in a cube formation with edge length {dist}", 8),
        ("{n} {shape1}s in a spiral pattern with radius {dist} and vertical spacing", None),
        ("Twelve {shape1}s arranged in an icosahedron pattern with radius {dist}", 12),
    ]

    for i in range(60):
        use_color = random.choice([True, False])
        dist = normalise(5, 15)
        axis = random.choice(["X", "Y", "Z"])
        n = random.randint(3, 6)

        if i < 24:  # Easy tasks with easy shapes
            template, count = random.choice(arrangement_templates_easy)
            shape1 = random.choice(shapes_by_difficulty["easy"])
            difficulty = "easy"
        elif i < 46:  # Medium tasks with medium shapes
            template, count = random.choice(arrangement_templates_medium)
            shape1 = random.choice(shapes_by_difficulty["easy"] + shapes_by_difficulty["medium"])
            difficulty = "medium"
        else:  # Hard tasks with hard shapes
            template, count = random.choice(arrangement_templates_hard)
            shape1 = random.choice(shapes_by_difficulty["medium"] + shapes_by_difficulty["hard"])
            difficulty = "hard"

        n = count if count is not None else n
        prompt = template.format(shape1=shape1, dist=dist, axis=axis, n=n)

        if use_color:
            attr = random.choice(colors)
            prompt = f"Create {prompt} using {attr} color."
        else:
            attr = random.choice([m for m in materials if m is not None])
            prompt = f"Create {prompt} using {attr} material."

        tasks.append({
            "id": f"symbolic_arrangement_{i+1}",
            "category": "symbolic_reasoning",
            "subcategory": "simple_spatial_arrangements",
            "difficulty": difficulty,
            "prompt": prompt
        })

    # ========================================
    # GEOMETRIC CONSTRUCTION (400 tasks)
    # Procedural generation, boolean operations, complex spatial reasoning
    # ========================================

    # 1. GEOMETRIC: Parameterized Primitives (100 tasks)
    parametric_templates = [
        ("arch with outer radius {r1}, inner radius {r2}, thickness {t}", "medium"),
        ("spiral with {n} rotations, radius {r}, pitch {p}", "hard"),
        ("helix with radius {r}, pitch {p}, making {n} complete rotations", "hard"),
        ("dome (hemisphere) with radius {r}", "easy"),
        ("torus with major radius {r1} and minor radius {r2}", "medium"),
        ("twisted cube: {size}x{size}x{h}, rotating {deg} degrees from bottom to top", "hard"),
        ("spiral staircase with {n} steps, each rotated {angle} degrees", "hard"),
        ("spring coil with {n} coils, radius {r}, pitch {p}", "hard"),
        ("star shape with {n} points, outer radius {r1}, inner radius {r2}", "medium"),
        ("gear with {n} teeth, radius {r}", "hard"),
        ("octagonal prism with side length {s}, height {h}", "medium"),
        ("hexagonal pyramid with base side {s}, height {h}", "medium"),
    ]

    for i in range(100):
        template, difficulty = random.choice(parametric_templates)
        use_color = random.choice([True, False])

        # Generate base parameters
        r1_base = normalise(6, 15)
        r2_base = normalise(2, 8)

        # Ensure r1 > r2 for templates that use both (arch, star, torus)
        # r1 should always be the outer/larger radius
        if r1_base <= r2_base:
            r1_base, r2_base = r2_base + normalise(1, 3), r2_base  # Ensure r1 > r2

        params = {
            'r': normalise(4, 12),
            'r1': r1_base,
            'r2': r2_base,
            't': normalise(1, 3),
            'n': random.randint(4, 10),
            'p': normalise(2, 6),
            'size': normalise(6, 12),
            'h': normalise(8, 20),
            'deg': random.choice([45, 90, 135, 180, 270]),
            'angle': random.choice([30, 45, 60, 90]),
            's': normalise(4, 10),
        }

        if use_color:
            attr = random.choice(colors)
            prompt = f"Create {with_article(template.format(**params))} using {attr} color."
        else:
            attr = random.choice(materials)
            if attr is not None:
                prompt = f"Create {with_article(template.format(**params))} using {attr} material."
            else:
                prompt = f"Create {with_article(template.format(**params))}."

        tasks.append({
            "id": f"geometric_parametric_{i+1}",
            "category": "geometric_construction",
            "subcategory": "parameterized_primitives",
            "difficulty": difficulty,
            "prompt": prompt
        })

    # 2. GEOMETRIC: Geometry Operations (100 tasks)
    # Boolean operations and spatial manipulations
    operation_templates = [
        # Boolean operations - subtract
        ("cube (size {s1}) with a spherical hole (radius {r}) carved from center", "subtract", "easy"),
        ("sphere (radius {r}) with a cubic cutout (size {s})", "subtract", "easy"),
        ("cube (size {s}) with cylindrical hole through it along Y-axis (radius {r})", "subtract", "medium"),
        ("cylinder (radius {r}, height {h}) with conical top removed", "subtract", "medium"),
        ("cube (size {s1}) with four cylindrical holes at corners (radius {r})", "subtract", "hard"),
        ("torus (major {r1}, minor {r2}) with sphere (radius {r}) subtracted from it", "subtract", "medium"),

        # Boolean operations - intersect
        ("two intersecting cylinders (vertical: radius {r1}, height {h1}; horizontal: radius {r2}, height {h2}), keep intersection only", "intersect", "medium"),
        ("torus (major {r1}, minor {r2}) intersected with a cube (size {s})", "intersect", "medium"),
        ("sphere (radius {r}) intersected with cube (size {s})", "intersect", "easy"),
        ("three overlapping cubes, return their intersection", "intersect", "hard"),

        # Boolean operations - union
        ("three overlapping spheres (radius {r}) at positions ({x1},0,0), ({x2},0,0), (0,0,{z}), return their union", "union", "hard"),
        ("cube (size {s}) and sphere (radius {r}) at same position, return union", "union", "easy"),
        ("cylinder (radius {r}, height {h1}) and cone (radius {r}, height {h1}) joined at their bases", "union", "medium"),

        # Spatial placement operations
        ("cube (size {s}) placed on top of a cylinder (radius {r}, height {h1})", "placement", "easy"),
        ("sphere (radius {r}) placed next to a pyramid (base {s}, height {h1})", "placement", "easy"),
        ("torus (major {r1}, minor {r2}) placed around a cylinder (radius {r}, height {h1})", "placement", "medium"),

        # Cut and place operations
        ("sphere (radius {r}) cut in half, with halves placed {dist} units apart", "cut_and_place", "medium"),
        ("cube (size {s}) cut in half and one half placed next to the other", "cut_and_place", "medium"),
        ("cylinder (radius {r}, height {h1}) split into two halves placed on opposite sides", "cut_and_place", "medium"),
        ("pyramid (base {s}, height {h1}) cut diagonally and pieces separated", "cut_and_place", "hard"),
    ]

    for i in range(100):
        template, op_type, difficulty = random.choice(operation_templates)
        use_color = random.choice([True, False])

        params = {
            's': normalise(8, 15),
            's1': normalise(10, 18),
            'r': normalise(3, 8),
            'r1': normalise(5, 12),
            'r2': normalise(3, 8),
            'h': normalise(10, 20),
            'h1': normalise(10, 20),
            'h2': normalise(10, 20),
            'x1': normalise(-8, -4),
            'x2': normalise(4, 8),
            'z': normalise(4, 8),
            'dist': normalise(5, 12),
        }

        if use_color:
            attr = random.choice(colors)
            prompt = f"Create a {template.format(**params)} using {attr} color."
        else:
            attr = random.choice(materials)
            if attr is not None:
                prompt = f"Create a {template.format(**params)} using {attr} material."
            else:
                prompt = f"Create a {template.format(**params)}"

        tasks.append({
            "id": f"geometric_operations_{i+1}",
            "category": "geometric_construction",
            "subcategory": "geometry_operations",
            "operation": op_type,
            "difficulty": difficulty,
            "prompt": prompt
        })

    # 3. GEOMETRIC: Iterative Construction (100 tasks)
    iterative_templates = [
        ("spiral staircase with {n} steps, each rotated {deg} degrees and elevated {h} units", "medium"),
        ("row of {n} columns (cylinders: radius {r}, height {h1}), spaced {d} units apart along X-axis", "easy"),
        ("circular arrangement of {n} spheres (radius {r}) in a circle of radius {R} at Y=0", "easy"),
        ("gradient structure: {n} cubes increasing in size from {s1} to {s2}, stacked vertically with {d} unit spacing", "medium"),
        ("pyramid with {n} layers, each layer a square of cubes decreasing upward", "hard"),
        ("wave pattern: {n} cylinders (radius {r}, height {h1}) with sinusoidal height variation", "hard"),
        ("tunnel: {n} rings (torus-shaped) spaced {d} units apart", "medium"),
        ("DNA helix: two intertwined spirals with {n} spheres each", "hard"),
        ("fractal tree: trunk with {n} recursive branches", "hard"),
        ("ziggurat: {n} levels of decreasing platform sizes stacked on top of each other", "medium"),
    ]

    for i in range(100):
        template, difficulty = random.choice(iterative_templates)
        use_color = random.choice([True, False])

        params = {
            'n': random.randint(5, 12),
            'deg': random.choice([30, 45, 60, 90]),
            'h': normalise(2, 5),
            'h1': normalise(5, 15),
            'r': normalise(1, 4),
            'R': normalise(8, 15),
            'd': normalise(3, 8),
            's1': normalise(2, 4),
            's2': normalise(6, 12),
        }

        if use_color:
            attr = random.choice(colors)
            prompt = f"Build {with_article(template.format(**params))} using {attr} color."
        else:
            attr = random.choice(materials)
            if attr is not None:
                prompt = f"Build {with_article(template.format(**params))} using {attr} material."
            else:
                prompt = f"Build {with_article(template.format(**params))}."

        tasks.append({
            "id": f"geometric_iterative_{i+1}",
            "category": "geometric_construction",
            "subcategory": "iterative_construction",
            "difficulty": difficulty,
            "prompt": prompt
        })

    # 4. GEOMETRIC: Surface Generation (100 tasks)
    surface_templates = [
        ("smooth sphere (radius {r}) with {n} smoothing iterations", "easy"),
        ("organic blob: sphere (radius {r}) with {n} random protrusions, smoothed", "medium"),
        ("terrain surface: {w}x{d} grid with wave height variation (amplitude {a})", "hard"),
        ("smooth torus (major {r1}, minor {r2}) with {n} smoothing iterations", "medium"),
        ("bumpy sphere: sphere (radius {r}) with random height variation", "medium"),
        ("terrain with {n} peaks of varying heights", "hard"),
        ("flowing surface: parametric wave pattern {w}x{d} grid", "hard"),
    ]

    for i in range(100):
        template, difficulty = random.choice(surface_templates)
        use_color = random.choice([True, False])

        params = {
            'r': normalise(5, 12),
            'r1': normalise(8, 15),
            'r2': normalise(2, 5),
            'n': random.randint(2, 5),
            'w': normalise(15, 30),
            'd': normalise(15, 30),
            'a': normalise(3, 8),
        }

        if use_color:
            attr = random.choice(colors)
            prompt = f"Generate {with_article(template.format(**params))} using {attr} color."
        else:
            attr = random.choice(materials)
            if attr is not None:
                prompt = f"Generate {with_article(template.format(**params))} using {attr} material."
            else:
                prompt = f"Generate {with_article(template.format(**params))}."

        tasks.append({
            "id": f"geometric_surface_{i+1}",
            "category": "geometric_construction",
            "subcategory": "surface_generation",
            "difficulty": difficulty,
            "prompt": prompt
        })

    # ========================================
    # ARTISTIC COMPOSITION (500 tasks)
    # Creative spatial reasoning, world knowledge, aesthetic judgment
    # ========================================

    # For artistic tasks, we'll primarily use colors (more natural for art)
    # but occasionally use materials for variety

    # 1. ARTISTIC: Everyday Objects (100 tasks)
    # Each item is unique - no duplicates
    everyday_objects = [
        # Furniture (15 items)
        ("dining chair", "dining chair with seat, backrest, and four legs", "medium"),
        ("office chair", "office chair with wheels and armrests", "hard"),
        ("rocking chair", "rocking chair with curved base", "hard"),
        ("dining table", "rectangular dining table with legs", "easy"),
        ("coffee table", "low coffee table", "easy"),
        ("writing desk", "writing desk with drawers", "medium"),
        ("three-seat sofa", "three-seat sofa with cushions", "hard"),
        ("single bed", "single bed with headboard", "medium"),
        ("bunk bed", "bunk bed with ladder", "hard"),
        ("tall bookshelf", "tall bookshelf with five shelves", "medium"),
        ("bedside lamp", "bedside lamp with shade", "medium"),
        ("floor lamp", "tall floor lamp", "medium"),
        ("bar stool", "bar stool with footrest", "medium"),
        ("kitchen cabinet", "kitchen cabinet with doors", "medium"),
        ("wardrobe closet", "wardrobe with double doors", "hard"),

        # Kitchen items (15 items)
        ("coffee mug", "coffee mug with handle", "easy"),
        ("cereal bowl", "cereal bowl", "easy"),
        ("dinner plate", "round dinner plate", "easy"),
        ("soup spoon", "soup spoon", "medium"),
        ("dinner fork", "dinner fork with four prongs", "medium"),
        ("butter knife", "butter knife", "easy"),
        ("chef knife", "chef knife with blade", "medium"),
        ("ceramic teapot", "ceramic teapot with spout and lid", "hard"),
        ("water bottle", "water bottle with cap", "easy"),
        ("wine glass", "wine glass with stem and base", "medium"),
        ("champagne flute", "tall champagne flute", "medium"),
        ("cooking pot", "cooking pot with two handles", "medium"),
        ("frying pan", "frying pan with handle", "medium"),
        ("cutting board", "rectangular cutting board", "easy"),
        ("salt shaker", "salt shaker", "easy"),

        # Electronics (15 items)
        ("desktop computer", "desktop computer with monitor and tower", "hard"),
        ("laptop computer", "open laptop computer", "medium"),
        ("smartphone", "smartphone with screen", "easy"),
        ("tablet device", "tablet with stand", "easy"),
        ("mechanical keyboard", "mechanical keyboard with keys", "medium"),
        ("wireless mouse", "wireless computer mouse", "easy"),
        ("over-ear headphones", "over-ear headphones", "medium"),
        ("bluetooth speaker", "cylindrical bluetooth speaker", "easy"),
        ("DSLR camera", "DSLR camera with lens", "hard"),
        ("flat screen TV", "flat screen television on stand", "medium"),
        ("studio microphone", "studio microphone on stand", "medium"),
        ("game controller", "video game controller with buttons", "medium"),
        ("smartwatch", "smartwatch", "easy"),
        ("wireless earbuds case", "wireless earbuds charging case", "easy"),
        ("USB flash drive", "USB flash drive", "easy"),

        # Tools (10 items)
        ("claw hammer", "claw hammer with wooden handle", "medium"),
        ("phillips screwdriver", "phillips head screwdriver", "easy"),
        ("adjustable wrench", "adjustable wrench", "medium"),
        ("pair of scissors", "pair of scissors", "hard"),
        ("wooden pencil", "wooden pencil with eraser", "easy"),
        ("ballpoint pen", "ballpoint pen with cap", "easy"),
        ("tape measure", "tape measure", "medium"),
        ("pliers", "pliers with handles", "medium"),
        ("saw", "hand saw with teeth", "medium"),
        ("drill", "power drill", "hard"),

        # Miscellaneous (15 items)
        ("hardcover book", "hardcover book", "easy"),
        ("cardboard box", "open cardboard box", "easy"),
        ("hiking backpack", "hiking backpack with straps", "hard"),
        ("open umbrella", "open umbrella", "hard"),
        ("analog clock", "analog wall clock with hands", "medium"),
        ("hourglass timer", "hourglass sand timer", "medium"),
        ("mechanical gear", "mechanical gear with teeth", "hard"),
        ("door key", "metal door key", "medium"),
        ("padlock", "padlock with shackle", "medium"),
        ("gold trophy", "gold trophy cup with handles", "medium"),

        # Additional items to reach 100 (35 more items)
        # Office/School Supplies (10 items)
        ("stapler", "desktop stapler", "medium"),
        ("paper clip", "metal paper clip", "easy"),
        ("binder", "3-ring binder", "easy"),
        ("notebook", "spiral notebook", "easy"),
        ("ruler", "straight ruler with markings", "easy"),
        ("eraser", "rectangular eraser", "easy"),
        ("marker", "highlighter marker", "easy"),
        ("clipboard", "clipboard with clip", "medium"),
        ("calculator", "scientific calculator", "medium"),
        ("globe", "desk globe on stand", "medium"),
        # Home Items (10 items)
        ("picture frame", "rectangular picture frame", "easy"),
        ("flower pot", "ceramic flower pot", "easy"),
        ("candle", "pillar candle", "easy"),
        ("vase", "decorative vase", "medium"),
        ("mirror", "wall mirror with frame", "medium"),
        ("cushion", "throw cushion", "easy"),
        ("rug", "rectangular area rug", "easy"),
        ("curtains", "window curtains", "medium"),
        ("plant pot", "hanging plant pot", "medium"),
        ("doormat", "welcome doormat", "easy"),
        # Sports Equipment (8 items)
        ("basketball", "basketball with lines", "medium"),
        ("tennis racket", "tennis racket", "medium"),
        ("golf club", "golf club with head", "medium"),
        ("skateboard", "skateboard with wheels", "medium"),
        ("bowling ball", "bowling ball", "easy"),
        ("baseball bat", "baseball bat", "easy"),
        ("hockey stick", "hockey stick", "easy"),
        ("soccer ball", "soccer ball with hexagons", "medium"),
        # Containers (7 items)
        ("jar", "glass jar with lid", "easy"),
        ("basket", "woven basket", "medium"),
        ("trash can", "cylindrical trash can", "easy"),
        ("suitcase", "travel suitcase", "medium"),
        ("toolbox", "metal toolbox", "medium"),
        ("cooler", "ice cooler box", "medium"),
        ("storage box", "plastic storage box with lid", "easy"),
    ]

    # Sample without replacement to ensure uniqueness
    selected_objects = random.sample(everyday_objects, min(100, len(everyday_objects)))

    for i, (obj_type, obj_desc, difficulty) in enumerate(selected_objects):
        # For everyday objects, only sometimes specify color/material (40% of the time)
        # since many objects have natural associated appearances
        use_attribute = False
        article = get_article(obj_desc)

        if use_attribute:
            use_color = random.choice([True, True, True, False])  # 75% color, 25% material
            if use_color:
                attr = random.choice(colors)
                prompt = f"Create {article} {attr} {obj_desc}."
            else:
                attr = random.choice([m for m in materials if m is not None])
                prompt = f"Create {article} {obj_desc} made of {attr}."
        else:
            prompt = f"Create {article} {obj_desc}."

        tasks.append({
            "id": f"artistic_object_{i+1}",
            "category": "artistic_composition",
            "subcategory": "everyday_objects",
            "object_type": obj_type,
            "difficulty": difficulty,
            "prompt": prompt
        })

    # 2. ARTISTIC: Animals (60 tasks)
    # Each animal is unique - no duplicates
    animals = [
        # Domestic/Farm Animals (10 items)
        ("golden retriever", "golden retriever dog", "medium"),
        ("tabby cat", "tabby cat with stripes", "medium"),
        ("rabbit", "rabbit with long ears", "medium"),
        ("hamster", "hamster", "easy"),
        ("guinea pig", "guinea pig", "easy"),
        ("horse", "horse with mane and tail", "hard"),
        ("cow", "cow with horns", "hard"),
        ("pig", "pig with curly tail", "medium"),
        ("sheep", "sheep with wool", "medium"),
        ("rooster", "rooster with comb", "medium"),
        # Wild Mammals (10 items)
        ("lion", "lion with mane", "hard"),
        ("tiger", "tiger with stripes", "hard"),
        ("elephant", "elephant with trunk and tusks", "hard"),
        ("giraffe", "giraffe with long neck and spots", "hard"),
        ("zebra", "zebra with stripes", "hard"),
        ("bear", "grizzly bear", "hard"),
        ("wolf", "wolf", "medium"),
        ("fox", "red fox with bushy tail", "medium"),
        ("deer", "deer with antlers", "hard"),
        ("kangaroo", "kangaroo with pouch", "hard"),
        # Aquatic/Marine (8 items)
        ("dolphin", "dolphin with fin", "medium"),
        ("shark", "great white shark", "medium"),
        ("whale", "blue whale", "hard"),
        ("octopus", "octopus with 8 tentacles", "hard"),
        ("sea turtle", "sea turtle with shell", "medium"),
        ("jellyfish", "jellyfish with tentacles", "medium"),
        ("crab", "crab with claws", "medium"),
        ("starfish", "starfish with 5 arms", "easy"),
        # Birds (7 items)
        ("eagle", "bald eagle with spread wings", "hard"),
        ("owl", "owl with large eyes", "medium"),
        ("penguin", "penguin", "medium"),
        ("flamingo", "flamingo standing on one leg", "hard"),
        ("parrot", "colorful parrot", "medium"),
        ("peacock", "peacock with tail feathers", "hard"),
        ("hummingbird", "tiny hummingbird", "medium"),
        # Insects/Reptiles (5 items)
        ("butterfly", "butterfly with colorful wings", "medium"),
        ("dragonfly", "dragonfly with thin wings", "medium"),
        ("snake", "snake", "easy"),
        ("frog", "tree frog", "medium"),
        ("chameleon", "chameleon on branch", "hard"),

        # Additional animals to reach 60 (19 more items)
        # More mammals
        ("panda", "giant panda with black and white markings", "hard"),
        ("koala", "koala bear on branch", "medium"),
        ("sloth", "sloth hanging from branch", "medium"),
        ("rhino", "rhinoceros with horn", "hard"),
        ("hippo", "hippopotamus", "hard"),
        ("monkey", "monkey with long tail", "medium"),
        ("gorilla", "gorilla", "hard"),
        ("cheetah", "cheetah with spots", "hard"),
        ("leopard", "leopard with spots", "hard"),
        # More birds
        ("swan", "elegant swan", "medium"),
        ("duck", "duck", "easy"),
        ("crow", "black crow", "easy"),
        ("robin", "robin with red breast", "medium"),
        ("toucan", "toucan with large beak", "hard"),
        # More sea creatures
        ("seal", "seal", "medium"),
        ("walrus", "walrus with tusks", "hard"),
        ("lobster", "lobster with claws", "hard"),
        ("seahorse", "seahorse", "medium"),
        ("clownfish", "clownfish with stripes", "medium"),
    ]

    # Animal-specific poses to avoid nonsensical combinations
    mammal_poses = ["standing", "sitting", "lying down", "walking", "running", "jumping"]
    bird_poses = ["standing", "perching", "flying", "walking"]
    aquatic_poses = ["swimming", "floating", "diving"]
    insect_poses = ["resting", "flying", "crawling"]
    reptile_poses = ["resting", "crawling", "coiled"]  # coiled for snakes

    # Map animal types to appropriate poses
    animal_pose_map = {
        # Mammals
        "golden retriever": mammal_poses,
        "tabby cat": mammal_poses,
        "rabbit": mammal_poses,
        "hamster": ["sitting", "standing", "running"],
        "guinea pig": ["sitting", "standing", "walking"],
        "horse": mammal_poses,
        "cow": ["standing", "lying down", "walking"],
        "pig": ["standing", "lying down", "walking"],
        "sheep": ["standing", "lying down", "walking"],
        "rooster": bird_poses,
        "lion": mammal_poses,
        "tiger": mammal_poses,
        "elephant": ["standing", "walking"],
        "giraffe": ["standing", "walking"],
        "zebra": mammal_poses,
        "bear": mammal_poses,
        "wolf": mammal_poses,
        "fox": mammal_poses,
        "deer": mammal_poses,
        "kangaroo": ["standing", "jumping", "sitting"],
        # Aquatic
        "dolphin": aquatic_poses,
        "shark": aquatic_poses,
        "whale": aquatic_poses,
        "octopus": ["resting", "swimming"],
        "sea turtle": aquatic_poses,
        "jellyfish": ["floating", "swimming"],
        "crab": ["resting", "crawling"],
        "starfish": ["resting"],
        # Birds
        "eagle": bird_poses,
        "owl": ["perching", "standing", "flying"],
        "penguin": ["standing", "walking", "swimming"],
        "flamingo": ["standing"],
        "parrot": ["perching", "flying"],
        "peacock": ["standing", "displaying"],
        "hummingbird": ["hovering", "flying", "perching"],
        # Insects/Reptiles
        "butterfly": insect_poses,
        "dragonfly": ["resting", "flying", "hovering"],
        "snake": ["coiled", "slithering"],
        "frog": ["sitting", "jumping"],
        "chameleon": ["resting", "climbing"],
        # Additional animals
        "panda": mammal_poses,
        "koala": ["climbing", "resting", "sitting"],
        "sloth": ["hanging", "climbing", "resting"],
        "rhino": ["standing", "walking"],
        "hippo": ["standing", "walking", "swimming"],
        "monkey": mammal_poses,
        "gorilla": mammal_poses,
        "cheetah": mammal_poses,
        "leopard": mammal_poses,
        "swan": ["swimming", "floating", "standing"],
        "duck": ["swimming", "floating", "walking", "standing"],
        "crow": bird_poses,
        "robin": bird_poses,
        "toucan": ["perching", "flying"],
        "seal": aquatic_poses,
        "walrus": ["resting", "swimming"],
        "lobster": ["resting", "crawling"],
        "seahorse": ["floating", "swimming"],
        "clownfish": aquatic_poses,
    }

    # Sample without replacement to ensure uniqueness
    selected_animals = random.sample(animals, min(60, len(animals)))

    for i, (animal_type, animal_desc, difficulty) in enumerate(selected_animals):
        # Animals have natural colors, so never specify a color
        if i < 30:
            article = get_article(animal_desc)
            prompt = f"Create a simple geometric representation of {article} {animal_desc}."
        else:
            # Get appropriate poses for this animal type
            poses = animal_pose_map.get(animal_type, mammal_poses)
            pose = random.choice(poses)
            article = get_article(animal_desc)
            prompt = f"Create {article} {animal_desc} in a {pose} pose using basic geometric shapes."

        tasks.append({
            "id": f"artistic_animal_{i+1}",
            "category": "artistic_composition",
            "subcategory": "animals",
            "animal_type": animal_type,
            "difficulty": difficulty,
            "prompt": prompt
        })

    # 3. ARTISTIC: Vehicles (60 tasks)
    # Each vehicle is unique - no duplicates
    vehicles = [
        # Ground Vehicles - Personal (12 items)
        ("sedan car", "sedan car with body, 4 wheels, windows", "medium"),
        ("SUV", "SUV with tall body and 4 wheels", "medium"),
        ("pickup truck", "pickup truck with cargo bed", "medium"),
        ("convertible", "convertible car with open top", "hard"),
        ("sports car", "sleek sports car", "hard"),
        ("minivan", "minivan with sliding doors", "medium"),
        ("station wagon", "station wagon with extended back", "medium"),
        ("jeep", "off-road jeep", "medium"),
        ("limousine", "long limousine", "hard"),
        ("vintage car", "vintage 1950s car", "hard"),
        ("electric car", "modern electric car", "medium"),
        ("dune buggy", "open dune buggy", "medium"),
        # Two-Wheelers (6 items)
        ("mountain bike", "mountain bicycle with thick tires", "medium"),
        ("road bike", "road bicycle with thin tires", "medium"),
        ("motorcycle", "motorcycle with engine", "medium"),
        ("scooter", "motor scooter", "easy"),
        ("tricycle", "child's tricycle", "easy"),
        ("unicycle", "unicycle", "easy"),
        # Ground Vehicles - Commercial/Service (10 items)
        ("city bus", "city bus with windows", "hard"),
        ("school bus", "yellow school bus", "hard"),
        ("delivery van", "delivery van", "medium"),
        ("ambulance", "ambulance with cross", "medium"),
        ("fire truck", "fire truck with ladder", "hard"),
        ("police car", "police car with lights", "medium"),
        ("garbage truck", "garbage truck", "hard"),
        ("ice cream truck", "ice cream truck", "medium"),
        ("taxi cab", "yellow taxi cab", "medium"),
        ("food truck", "food truck with serving window", "hard"),
        # Aircraft (6 items)
        ("commercial airplane", "commercial passenger airplane", "hard"),
        ("helicopter", "helicopter with rotor blades", "hard"),
        ("fighter jet", "fighter jet with weapons", "hard"),
        ("biplane", "vintage biplane with two wings", "hard"),
        ("glider", "glider aircraft", "medium"),
        ("hot air balloon", "hot air balloon with basket", "medium"),
        # Watercraft (6 items)
        ("speedboat", "speedboat", "medium"),
        ("sailboat", "sailboat with mast and sail", "hard"),
        ("yacht", "luxury yacht", "hard"),
        ("submarine", "submarine with periscope", "medium"),
        ("cruise ship", "cruise ship with decks", "hard"),
        ("kayak", "kayak with paddle", "easy"),

        # Additional vehicles to reach 60 (18 more items)
        # More ground vehicles
        ("monster truck", "monster truck with huge tires", "hard"),
        ("formula race car", "formula one race car", "hard"),
        ("golf cart", "electric golf cart", "easy"),
        ("bulldozer", "construction bulldozer", "hard"),
        ("cement mixer", "cement mixer truck", "hard"),
        ("crane truck", "mobile crane truck", "hard"),
        ("tow truck", "tow truck with hook", "medium"),
        ("mail truck", "postal mail truck", "medium"),
        # More aircraft
        ("seaplane", "seaplane with floats", "hard"),
        ("hang glider", "hang glider", "medium"),
        ("paraglider", "paraglider with harness", "medium"),
        ("zeppelin", "zeppelin airship", "hard"),
        # More watercraft
        ("canoe", "canoe with paddles", "easy"),
        ("jet ski", "jet ski", "medium"),
        ("fishing boat", "small fishing boat", "medium"),
        ("rowboat", "wooden rowboat", "easy"),
        ("ferry boat", "passenger ferry", "hard"),
        ("hovercraft", "hovercraft", "hard"),
    ]

    # Sample without replacement to ensure uniqueness
    selected_vehicles = random.sample(vehicles, min(60, len(vehicles)))

    for i, (vehicle_type, vehicle_desc, difficulty) in enumerate(selected_vehicles):
        # Vehicles often have natural color associations, so only sometimes specify (40% of the time)
        use_color = False
        article = get_article(vehicle_desc)

        if use_color:
            color = random.choice(colors)
            prompt = f"Create {article} {color} {vehicle_desc}."
        else:
            prompt = f"Create {article} {vehicle_desc}."

        tasks.append({
            "id": f"artistic_vehicle_{i+1}",
            "category": "artistic_composition",
            "subcategory": "vehicles",
            "vehicle_type": vehicle_type,
            "difficulty": difficulty,
            "prompt": prompt
        })

    # 4. ARTISTIC: Housing & Buildings (60 tasks)
    # Each structure is unique - no duplicates
    structures = [
        # Residential (12 items)
        ("family house", "simple house with walls, roof, door, and windows", "medium"),
        ("cottage", "small cottage with thatched roof", "medium"),
        ("cabin", "wooden cabin", "medium"),
        ("villa", "Mediterranean villa", "hard"),
        ("mansion", "large mansion with multiple floors", "hard"),
        ("apartment building", "modern apartment building", "hard"),
        ("townhouse", "row townhouse", "medium"),
        ("farmhouse", "farmhouse with porch", "medium"),
        ("bungalow", "single-story bungalow", "easy"),
        ("mobile home", "mobile home trailer", "medium"),
        ("treehouse", "treehouse with ladder", "hard"),
        ("houseboat", "houseboat", "hard"),
        # Historical/Cultural (10 items)
        ("castle", "medieval castle with towers and walls", "hard"),
        ("palace", "grand palace with columns", "hard"),
        ("temple", "ancient temple with columns", "hard"),
        ("church", "church with steeple and cross", "hard"),
        ("mosque", "mosque with dome and minaret", "hard"),
        ("pagoda", "Asian pagoda with multiple tiers", "hard"),
        ("pyramid", "Egyptian-style pyramid", "medium"),
        ("roman colosseum", "Roman colosseum ruins", "hard"),
        ("medieval tower", "medieval stone tower", "medium"),
        ("viking longhouse", "Viking longhouse", "hard"),
        # Commercial/Public (10 items)
        ("skyscraper", "modern skyscraper", "hard"),
        ("office building", "office building with glass windows", "hard"),
        ("hospital", "hospital building with H sign", "hard"),
        ("school", "school building with flagpole", "medium"),
        ("library", "library with columns", "medium"),
        ("museum", "modern museum building", "hard"),
        ("stadium", "sports stadium", "hard"),
        ("shopping mall", "shopping mall", "hard"),
        ("gas station", "gas station with pumps", "medium"),
        ("restaurant", "restaurant building", "medium"),
        # Agricultural/Utility (8 items)
        ("barn", "red barn with doors", "medium"),
        ("windmill", "windmill with rotating blades", "hard"),
        ("lighthouse", "lighthouse with light chamber", "hard"),
        ("water tower", "water tower", "medium"),
        ("grain silo", "grain silo", "medium"),
        ("greenhouse", "greenhouse with glass panels", "medium"),
        ("shed", "storage shed", "easy"),
        ("well", "stone well with roof", "medium"),

        # Additional structures to reach 60 (18 more items)
        # More commercial buildings
        ("bank", "bank building with columns", "hard"),
        ("hotel", "multi-story hotel building", "hard"),
        ("theater", "theater with marquee", "hard"),
        ("cinema", "cinema building with screen room", "hard"),
        ("gym", "fitness gym building", "medium"),
        ("police station", "police station building", "medium"),
        ("fire station", "fire station with garage doors", "medium"),
        ("post office", "post office building", "medium"),
        # More residential
        ("penthouse", "penthouse apartment on rooftop", "hard"),
        ("studio apartment", "small studio apartment", "easy"),
        ("beach house", "beach house on stilts", "hard"),
        # More architectural structures
        ("clock tower", "clock tower with clock face", "hard"),
        ("observation tower", "observation tower with viewing platform", "hard"),
        ("gazebo", "garden gazebo with roof", "medium"),
        ("pergola", "pergola with lattice roof", "medium"),
        ("bridge", "arched bridge", "medium"),
        ("fountain", "decorative water fountain", "medium"),
    ]

    # Sample without replacement to ensure uniqueness
    selected_structures = random.sample(structures, min(60, len(structures)))

    for i, (struct_type, struct_desc, difficulty) in enumerate(selected_structures):
        # Buildings have natural material associations, so never specify color/material
        article = get_article(struct_desc)
        prompt = f"Build {article} {struct_desc}."

        tasks.append({
            "id": f"artistic_housing_{i+1}",
            "category": "artistic_composition",
            "subcategory": "housing_and_buildings",
            "structure_type": struct_type,
            "difficulty": difficulty,
            "prompt": prompt
        })

    # 5. ARTISTIC: Natural Forms (60 tasks)
    # Each natural form is unique - no duplicates
    natural_forms = [
        # Trees (10 items)
        ("oak tree", "oak tree with broad canopy", "medium"),
        ("pine tree", "pine/evergreen tree with conical shape", "medium"),
        ("palm tree", "palm tree with fronds", "hard"),
        ("willow tree", "weeping willow tree", "hard"),
        ("cherry blossom tree", "cherry blossom tree with pink flowers", "hard"),
        ("birch tree", "birch tree with white bark", "medium"),
        ("maple tree", "maple tree with distinctive leaves", "medium"),
        ("bonsai tree", "miniature bonsai tree", "hard"),
        ("baobab tree", "baobab tree with thick trunk", "hard"),
        ("bamboo grove", "cluster of bamboo stalks", "medium"),
        # Flowers (8 items)
        ("rose", "rose flower with petals", "hard"),
        ("sunflower", "sunflower with large head", "medium"),
        ("tulip", "tulip with cup-shaped flower", "medium"),
        ("daisy", "daisy with white petals", "easy"),
        ("lily", "lily flower", "medium"),
        ("orchid", "exotic orchid", "hard"),
        ("lotus", "lotus flower on water", "hard"),
        ("dandelion", "dandelion with seed head", "medium"),
        # Plants & Fungi (7 items)
        ("cactus", "cactus with spines", "medium"),
        ("succulent", "succulent plant", "easy"),
        ("fern", "fern with fronds", "medium"),
        ("mushroom", "mushroom with cap and stem", "easy"),
        ("toadstool", "red toadstool with spots", "medium"),
        ("venus flytrap", "venus flytrap carnivorous plant", "hard"),
        ("seaweed", "underwater seaweed", "medium"),
        # Terrain (8 items)
        ("mountain peak", "mountain with snow cap", "medium"),
        ("volcano", "volcano with crater", "medium"),
        ("canyon", "deep canyon with layers", "hard"),
        ("cliff face", "rocky cliff face", "medium"),
        ("boulder", "large boulder", "easy"),
        ("cave entrance", "cave entrance in rock", "medium"),
        ("waterfall", "cascading waterfall", "hard"),
        ("geyser", "erupting geyser", "hard"),
        # Sky & Space (7 items)
        ("cloud", "fluffy cloud", "easy"),
        ("sun", "sun with rays", "easy"),
        ("crescent moon", "crescent moon", "easy"),
        ("planet", "planet with rings (Saturn-like)", "medium"),
        ("comet", "comet with tail", "medium"),
        ("snowflake", "snowflake pattern", "hard"),
        ("rainbow", "rainbow arc", "medium"),

        # Additional natural forms to reach 60 (17 more items)
        # More trees
        ("redwood tree", "giant redwood tree", "hard"),
        ("cypress tree", "cypress tree", "medium"),
        ("magnolia tree", "magnolia tree with flowers", "hard"),
        ("olive tree", "olive tree with gnarled trunk", "medium"),
        # More plants
        ("ivy vine", "ivy vine climbing wall", "medium"),
        ("moss patch", "patch of green moss", "easy"),
        ("bush", "round bush", "easy"),
        ("hedge", "rectangular hedge", "easy"),
        ("coral", "coral reef formation", "hard"),
        # More terrain/geological
        ("iceberg", "floating iceberg", "medium"),
        ("sand dune", "sand dune", "easy"),
        ("river", "winding river", "medium"),
        ("lake", "calm lake", "medium"),
        ("stalagmite", "cave stalagmite formation", "medium"),
        ("crystal formation", "crystal cluster", "hard"),
        ("meteor", "meteor with trail", "medium"),
        ("island", "small island with palm tree", "hard"),
    ]

    # Natural colors mapping
    natural_colors = {
        "tree": ["green", "brown"],
        "oak": ["green", "brown"],
        "pine": ["green", "brown"],
        "palm": ["green", "brown"],
        "willow": ["green", "brown"],
        "cherry": ["pink", "green"],
        "birch": ["green", "white"],
        "maple": ["red", "orange", "green"],
        "bonsai": ["green", "brown"],
        "baobab": ["green", "brown"],
        "bamboo": ["green"],
        "rose": ["red", "pink", "white"],
        "sunflower": ["yellow"],
        "tulip": ["red", "yellow", "purple"],
        "daisy": ["white", "yellow"],
        "lily": ["white", "pink"],
        "orchid": ["purple", "pink", "white"],
        "lotus": ["pink", "white"],
        "dandelion": ["yellow", "white"],
        "cactus": ["green"],
        "succulent": ["green"],
        "fern": ["green"],
        "mushroom": ["brown", "white"],
        "toadstool": ["red"],
        "venus": ["green"],
        "seaweed": ["green", "brown"],
        "mountain": ["gray", "white"],
        "volcano": ["gray", "red", "brown"],
        "canyon": ["brown", "orange"],
        "cliff": ["gray", "brown"],
        "boulder": ["gray", "brown"],
        "cave": ["gray", "brown"],
        "waterfall": ["blue", "white"],
        "geyser": ["white", "blue"],
        "cloud": ["white", "gray"],
        "sun": ["yellow", "orange"],
        "crescent": ["yellow", "white"],
        "planet": ["blue", "orange", "yellow"],
        "comet": ["white", "blue"],
        "snowflake": ["white", "blue"],
        "rainbow": ["red", "orange", "yellow", "green", "blue", "purple"],
    }

    # Sample without replacement to ensure uniqueness
    selected_natural_forms = random.sample(natural_forms, min(60, len(natural_forms)))

    for i, (form_type, form_desc, difficulty) in enumerate(selected_natural_forms):
        # Natural forms have inherent colors (trees are green, etc.), so never specify color
        article = get_article(form_desc)
        prompt = f"Create {article} {form_desc}."

        tasks.append({
            "id": f"artistic_natural_{i+1}",
            "category": "artistic_composition",
            "subcategory": "natural_forms",
            "form_type": form_type,
            "difficulty": difficulty,
            "prompt": prompt
        })

    # 6. ARTISTIC: Fruits (40 tasks)
    # Each fruit is unique - no duplicates
    fruits = [
        # Common Fruits (10 items)
        ("apple", "round apple", "easy"),
        ("banana", "curved banana", "easy"),
        ("orange", "round orange", "easy"),
        ("lemon", "oval lemon", "easy"),
        ("lime", "small lime", "easy"),
        ("pear", "pear with narrow top", "easy"),
        ("peach", "fuzzy peach", "medium"),
        ("plum", "small plum", "easy"),
        ("apricot", "apricot", "easy"),
        ("nectarine", "nectarine", "medium"),
        # Berries (6 items)
        ("strawberry", "strawberry with seeds", "medium"),
        ("blueberry", "tiny blueberry", "easy"),
        ("raspberry", "raspberry with bumpy texture", "medium"),
        ("blackberry", "blackberry", "medium"),
        ("cherry", "cherry pair with stems", "easy"),
        ("grape bunch", "bunch of grapes", "hard"),
        # Tropical Fruits (8 items)
        ("pineapple", "pineapple with spiky crown", "hard"),
        ("mango", "mango", "medium"),
        ("papaya", "papaya", "medium"),
        ("coconut", "brown hairy coconut", "medium"),
        ("kiwi", "fuzzy kiwi", "easy"),
        ("passion fruit", "passion fruit", "medium"),
        ("dragonfruit", "dragonfruit with scales", "hard"),
        ("starfruit", "star-shaped starfruit", "medium"),
        # Melons & Large Fruits (6 items)
        ("watermelon slice", "watermelon wedge", "medium"),
        ("cantaloupe", "cantaloupe with netted skin", "medium"),
        ("honeydew", "honeydew melon", "medium"),
        ("avocado", "avocado with pit", "medium"),
        ("pomegranate", "pomegranate with seeds", "hard"),
        ("fig", "fig with teardrop shape", "medium"),

        # Additional fruits to reach 45 (15 more items)
        # Citrus fruits
        ("grapefruit", "large grapefruit", "easy"),
        ("tangerine", "small tangerine", "easy"),
        ("kumquat", "tiny oval kumquat", "easy"),
        ("blood orange", "blood orange with red interior", "medium"),
        # Exotic fruits
        ("lychee", "lychee with textured shell", "medium"),
        ("rambutan", "hairy rambutan fruit", "hard"),
        ("guava", "round guava", "medium"),
        ("persimmon", "persimmon fruit", "medium"),
        ("jackfruit", "large spiky jackfruit", "hard"),
        ("durian", "spiky durian fruit", "hard"),
        # Stone fruits and berries
        ("gooseberry", "small gooseberry", "easy"),
        ("cranberry", "small red cranberry", "easy"),
        ("mulberry", "mulberry cluster", "medium"),
        ("date", "date fruit", "easy"),
        ("tamarind", "tamarind pod", "medium"),
    ]

    fruit_colors = {
        "apple": ["red", "green", "yellow"],
        "banana": ["yellow"],
        "orange": ["orange"],
        "lemon": ["yellow"],
        "lime": ["green"],
        "pear": ["green", "yellow"],
        "peach": ["orange", "pink"],
        "plum": ["purple"],
        "apricot": ["orange"],
        "nectarine": ["orange", "red"],
        "strawberry": ["red"],
        "blueberry": ["blue"],
        "raspberry": ["red", "pink"],
        "blackberry": ["purple"],
        "cherry": ["red"],
        "grape bunch": ["purple", "green"],
        "pineapple": ["yellow"],
        "mango": ["orange", "yellow"],
        "papaya": ["orange"],
        "coconut": ["brown"],
        "kiwi": ["brown", "green"],
        "passion fruit": ["purple"],
        "dragonfruit": ["pink"],
        "starfruit": ["yellow"],
        "watermelon slice": ["green", "red"],
        "cantaloupe": ["orange"],
        "honeydew": ["green"],
        "avocado": ["green"],
        "pomegranate": ["red"],
        "fig": ["purple", "brown"],
    }

    # Sample without replacement to ensure uniqueness
    selected_fruits = random.sample(fruits, min(40, len(fruits)))

    for i, (fruit_type, fruit_desc, difficulty) in enumerate(selected_fruits):
        # Fruits have very strong natural color associations, so never specify color
        article = get_article(fruit_desc)
        if i < 15:
            prompt = f"Create {article} {fruit_desc}."
        else:
            prompt = f"Create a realistic {fruit_desc}."

        tasks.append({
            "id": f"artistic_fruit_{i+1}",
            "category": "artistic_composition",
            "subcategory": "fruits",
            "fruit_type": fruit_type,
            "difficulty": difficulty,
            "prompt": prompt
        })

    # 7. ARTISTIC: Writing Systems - Words (L1) (60 tasks)
    # Each word/script combination is unique - no duplicates
    writing_words = [
        # Latin words (15 items)
        ("Latin", "HELLO", "Create the word 'HELLO' in Latin script using {color} color.", "medium"),
        ("Latin", "WORLD", "Create the word 'WORLD' in Latin script using {color} color.", "medium"),
        ("Latin", "CODE", "Create the word 'CODE' in Latin script using {color} color.", "easy"),
        ("Latin", "VOXEL", "Create the word 'VOXEL' in Latin script using {color} color.", "medium"),
        ("Latin", "BLOCK", "Create the word 'BLOCK' in Latin script using {color} color.", "medium"),
        ("Latin", "PIXEL", "Create the word 'PIXEL' in Latin script using {color} color.", "medium"),
        ("Latin", "CUBE", "Create the word 'CUBE' in Latin script using {color} color.", "easy"),
        ("Latin", "SPACE", "Create the word 'SPACE' in Latin script using {color} color.", "medium"),
        ("Latin", "GAME", "Create the word 'GAME' in Latin script using {color} color.", "easy"),
        ("Latin", "LOVE", "Create the word 'LOVE' in Latin script using {color} color.", "easy"),
        ("Latin", "PEACE", "Create the word 'PEACE' in Latin script using {color} color.", "medium"),
        ("Latin", "META", "Create the word 'META' in Latin script using {color} color.", "easy"),
        ("Latin", "FUTURE", "Create the word 'FUTURE' in Latin script using {color} color.", "medium"),
        ("Latin", "DREAM", "Create the word 'DREAM' in Latin script using {color} color.", "medium"),
        ("Latin", "STAR", "Create the word 'STAR' in Latin script using {color} color.", "easy"),
        # Chinese characters (10 items)
        ("Chinese", "你好", "Create the Chinese characters '你好' (Hello) using {color} color.", "hard"),
        ("Chinese", "世界", "Create the Chinese characters '世界' (World) using {color} color.", "hard"),
        ("Chinese", "代码", "Create the Chinese characters '代码' (Code) using {color} color.", "hard"),
        ("Chinese", "艺术", "Create the Chinese characters '艺术' (Art) using {color} color.", "hard"),
        ("Chinese", "和平", "Create the Chinese characters '和平' (Peace) using {color} color.", "hard"),
        ("Chinese", "梦想", "Create the Chinese characters '梦想' (Dream) using {color} color.", "hard"),
        ("Chinese", "未来", "Create the Chinese characters '未来' (Future) using {color} color.", "hard"),
        ("Chinese", "星星", "Create the Chinese characters '星星' (Star) using {color} color.", "hard"),
        ("Chinese", "爱", "Create the Chinese character '爱' (Love) using {color} color.", "hard"),
        ("Chinese", "光", "Create the Chinese character '光' (Light) using {color} color.", "medium"),
        # Japanese Hiragana (6 items)
        ("Japanese", "こんにちは", "Create the Japanese Hiragana 'こんにちは' (Hello) using {color} color.", "hard"),
        ("Japanese", "さくら", "Create the Japanese Hiragana 'さくら' (Cherry Blossom) using {color} color.", "hard"),
        ("Japanese", "ゆめ", "Create the Japanese Hiragana 'ゆめ' (Dream) using {color} color.", "medium"),
        ("Japanese", "あい", "Create the Japanese Hiragana 'あい' (Love) using {color} color.", "medium"),
        ("Japanese", "ほし", "Create the Japanese Hiragana 'ほし' (Star) using {color} color.", "medium"),
        ("Japanese", "そら", "Create the Japanese Hiragana 'そら' (Sky) using {color} color.", "medium"),
        # Korean Hangul (5 items)
        ("Korean", "안녕", "Create the Korean Hangul '안녕' (Hello) using {color} color.", "hard"),
        ("Korean", "사랑", "Create the Korean Hangul '사랑' (Love) using {color} color.", "hard"),
        ("Korean", "꿈", "Create the Korean Hangul '꿈' (Dream) using {color} color.", "medium"),
        ("Korean", "별", "Create the Korean Hangul '별' (Star) using {color} color.", "medium"),
        ("Korean", "평화", "Create the Korean Hangul '평화' (Peace) using {color} color.", "hard"),
        # Cyrillic words (6 items)
        ("Cyrillic", "ПРИВЕТ", "Create the word 'ПРИВЕТ' (Hello) in Cyrillic script using {color} color.", "medium"),
        ("Cyrillic", "МИР", "Create the word 'МИР' (World/Peace) in Cyrillic script using {color} color.", "medium"),
        ("Cyrillic", "КОД", "Create the word 'КОД' (Code) in Cyrillic script using {color} color.", "easy"),
        ("Cyrillic", "МЕЧТА", "Create the word 'МЕЧТА' (Dream) in Cyrillic script using {color} color.", "medium"),
        ("Cyrillic", "ЛЮБОВЬ", "Create the word 'ЛЮБОВЬ' (Love) in Cyrillic script using {color} color.", "hard"),
        ("Cyrillic", "ЗВЕЗДА", "Create the word 'ЗВЕЗДА' (Star) in Cyrillic script using {color} color.", "hard"),
        # Greek words (5 items)
        ("Greek", "ΓΕΙΑ", "Create the word 'ΓΕΙΑ' (Hello) in Greek script using {color} color.", "medium"),
        ("Greek", "ΚΟΣΜΟΣ", "Create the word 'ΚΟΣΜΟΣ' (World) in Greek script using {color} color.", "hard"),
        ("Greek", "ΑΓΑΠΗ", "Create the word 'ΑΓΑΠΗ' (Love) in Greek script using {color} color.", "hard"),
        ("Greek", "ΟΝΕΙΡΟ", "Create the word 'ΟΝΕΙΡΟ' (Dream) in Greek script using {color} color.", "hard"),
        ("Greek", "ΑΣΤΕΡΙ", "Create the word 'ΑΣΤΕΡΙ' (Star) in Greek script using {color} color.", "hard"),
        # Arabic words (5 items)
        ("Arabic", "مرحبا", "Create the word 'مرحبا' (Hello) in Arabic script using {color} color.", "hard"),
        ("Arabic", "عالم", "Create the word 'عالم' (World) in Arabic script using {color} color.", "hard"),
        ("Arabic", "حب", "Create the word 'حب' (Love) in Arabic script using {color} color.", "medium"),
        ("Arabic", "سلام", "Create the word 'سلام' (Peace) in Arabic script using {color} color.", "hard"),
        ("Arabic", "نجم", "Create the word 'نجم' (Star) in Arabic script using {color} color.", "medium"),
        # Hebrew words (4 items)
        ("Hebrew", "שלום", "Create the word 'שלום' (Hello/Peace) in Hebrew script using {color} color.", "hard"),
        ("Hebrew", "אהבה", "Create the word 'אהבה' (Love) in Hebrew script using {color} color.", "hard"),
        ("Hebrew", "חלום", "Create the word 'חלום' (Dream) in Hebrew script using {color} color.", "hard"),
        ("Hebrew", "כוכב", "Create the word 'כוכב' (Star) in Hebrew script using {color} color.", "hard"),
        # Devanagari words (4 items)
        ("Devanagari", "नमस्ते", "Create the word 'नमस्ते' (Namaste) in Devanagari script using {color} color.", "hard"),
        ("Devanagari", "कला", "Create the word 'कला' (Art) in Devanagari script using {color} color.", "medium"),
        ("Devanagari", "प्रेम", "Create the word 'प्रेम' (Love) in Devanagari script using {color} color.", "hard"),
        ("Devanagari", "शांति", "Create the word 'शांति' (Peace) in Devanagari script using {color} color.", "hard"),
        # Thai (3 items)
        ("Thai", "สวัสดี", "Create the word 'สวัสดี' (Hello) in Thai script using {color} color.", "hard"),
        ("Thai", "รัก", "Create the word 'รัก' (Love) in Thai script using {color} color.", "hard"),
        ("Thai", "ดาว", "Create the word 'ดาว' (Star) in Thai script using {color} color.", "medium"),
        # Emoji (5 items)
        ("Emoji", "😀🌍", "Create the emoji sequence '😀🌍' (Happy Face + Earth).", "medium"),
        ("Emoji", "🚀⭐", "Create the emoji sequence '🚀⭐' (Rocket + Star).", "medium"),
        ("Emoji", "❤️", "Create the emoji '❤️' (Heart).", "easy"),
        ("Emoji", "🌟", "Create the emoji '🌟' (Glowing Star).", "easy"),
        ("Emoji", "🎮", "Create the emoji '🎮' (Game Controller).", "medium"),
    ]

    # Sample without replacement to ensure uniqueness
    selected_words = random.sample(writing_words, min(60, len(writing_words)))

    for i, (script, word, prompt_template, difficulty) in enumerate(selected_words):
        color = random.choice(colors)
        prompt = prompt_template.format(color=color)

        tasks.append({
            "id": f"artistic_writing_words_{i+1}",
            "category": "artistic_composition",
            "subcategory": "writing_systems_words",
            "script": script,
            "word": word,
            "difficulty": difficulty,
            "prompt": prompt
        })

    # 8. ARTISTIC: Writing Systems - Sentences (L2) (60 tasks)
    # Each sentence/script combination is unique - no duplicates
    writing_sentences = [
        # Latin sentences (15 items)
        ("Latin", "HELLO WORLD", "Create the sentence 'HELLO WORLD' in Latin script using a {color} color with proper spacing between words.", "hard"),
        ("Latin", "GAME ON", "Create the sentence 'GAME ON' in Latin script using a {color} color with proper spacing.", "medium"),
        ("Latin", "CODE ART", "Create the sentence 'CODE ART' in Latin script using a {color} color with proper spacing.", "medium"),
        ("Latin", "GOOD DAY", "Create the sentence 'GOOD DAY' in Latin script using a {color} color with proper spacing.", "medium"),
        ("Latin", "BLOCK WORLD", "Create the sentence 'BLOCK WORLD' in Latin script using a {color} color with proper spacing.", "hard"),
        ("Latin", "HELLO FRIEND", "Create the sentence 'HELLO FRIEND' in Latin script using a {color} color with proper spacing.", "hard"),
        ("Latin", "LOVE PEACE", "Create the sentence 'LOVE PEACE' in Latin script using a {color} color with proper spacing.", "hard"),
        ("Latin", "DREAM BIG", "Create the sentence 'DREAM BIG' in Latin script using a {color} color with proper spacing.", "medium"),
        ("Latin", "STAY STRONG", "Create the sentence 'STAY STRONG' in Latin script using a {color} color with proper spacing.", "hard"),
        ("Latin", "THINK FAST", "Create the sentence 'THINK FAST' in Latin script using a {color} color with proper spacing.", "hard"),
        ("Latin", "BE BRAVE", "Create the sentence 'BE BRAVE' in Latin script using a {color} color with proper spacing.", "medium"),
        ("Latin", "PLAY HARD", "Create the sentence 'PLAY HARD' in Latin script using a {color} color with proper spacing.", "medium"),
        ("Latin", "FLY HIGH", "Create the sentence 'FLY HIGH' in Latin script using a {color} color with proper spacing.", "medium"),
        ("Latin", "GO BEYOND", "Create the sentence 'GO BEYOND' in Latin script using a {color} color with proper spacing.", "hard"),
        ("Latin", "NEW WORLD", "Create the sentence 'NEW WORLD' in Latin script using a {color} color with proper spacing.", "hard"),
        # Chinese sentences (10 items)
        ("Chinese", "你好世界", "Create the Chinese sentence '你好世界' (Hello World) using a {color} color.", "hard"),
        ("Chinese", "人工智能", "Create the Chinese sentence '人工智能' (Artificial Intelligence) using a {color} color.", "hard"),
        ("Chinese", "三维艺术", "Create the Chinese sentence '三维艺术' (3D Art) using a {color} color.", "hard"),
        ("Chinese", "代码世界", "Create the Chinese sentence '代码世界' (Code World) using a {color} color.", "hard"),
        ("Chinese", "和平万岁", "Create the Chinese sentence '和平万岁' (Long Live Peace) using a {color} color.", "hard"),
        ("Chinese", "梦想成真", "Create the Chinese sentence '梦想成真' (Dreams Come True) using a {color} color.", "hard"),
        ("Chinese", "勇往直前", "Create the Chinese sentence '勇往直前' (Go Forward Bravely) using a {color} color.", "hard"),
        ("Chinese", "心想事成", "Create the Chinese sentence '心想事成' (May All Wishes Come True) using a {color} color.", "hard"),
        ("Chinese", "未来可期", "Create the Chinese sentence '未来可期' (Future is Promising) using a {color} color.", "hard"),
        ("Chinese", "生生不息", "Create the Chinese sentence '生生不息' (Life Goes On) using a {color} color.", "hard"),
        # Japanese sentences (6 items)
        ("Japanese", "おはよう", "Create the Japanese Hiragana 'おはよう' (Good Morning) using a {color} color.", "hard"),
        ("Japanese", "ありがとう", "Create the Japanese Hiragana 'ありがとう' (Thank You) using a {color} color.", "hard"),
        ("Japanese", "がんばって", "Create the Japanese Hiragana 'がんばって' (Do Your Best) using a {color} color.", "hard"),
        ("Japanese", "だいすき", "Create the Japanese Hiragana 'だいすき' (I Love You) using a {color} color.", "hard"),
        ("Japanese", "またね", "Create the Japanese Hiragana 'またね' (See You) using a {color} color.", "medium"),
        ("Japanese", "いいね", "Create the Japanese Hiragana 'いいね' (Nice/Good) using a {color} color.", "medium"),
        # Korean sentences (5 items)
        ("Korean", "안녕하세요", "Create the Korean Hangul '안녕하세요' (Hello - formal) using a {color} color.", "hard"),
        ("Korean", "감사합니다", "Create the Korean Hangul '감사합니다' (Thank You) using a {color} color.", "hard"),
        ("Korean", "사랑해요", "Create the Korean Hangul '사랑해요' (I Love You) using a {color} color.", "hard"),
        ("Korean", "화이팅", "Create the Korean Hangul '화이팅' (Fighting/You Can Do It) using a {color} color.", "hard"),
        ("Korean", "행복해", "Create the Korean Hangul '행복해' (I'm Happy) using a {color} color.", "hard"),
        # Cyrillic sentences (6 items)
        ("Cyrillic", "ПРИВЕТ МИР", "Create the sentence 'ПРИВЕТ МИР' (Hello World) in Cyrillic script using a {color} color.", "hard"),
        ("Cyrillic", "КОД ИИ", "Create the sentence 'КОД ИИ' (Code AI) in Cyrillic script using a {color} color.", "medium"),
        ("Cyrillic", "ДОБРЫЙ ДЕНЬ", "Create the sentence 'ДОБРЫЙ ДЕНЬ' (Good Day) in Cyrillic script using a {color} color.", "hard"),
        ("Cyrillic", "БЛОК АРТ", "Create the sentence 'БЛОК АРТ' (Block Art) in Cyrillic script using a {color} color.", "medium"),
        ("Cyrillic", "МЕЧТА ЖИВА", "Create the sentence 'МЕЧТА ЖИВА' (Dream is Alive) in Cyrillic script using a {color} color.", "hard"),
        ("Cyrillic", "БУДЬ СМЕЛЫМ", "Create the sentence 'БУДЬ СМЕЛЫМ' (Be Brave) in Cyrillic script using a {color} color.", "hard"),
        # Greek sentences (4 items)
        ("Greek", "ΓΕΙΑ ΣΟΥ", "Create the sentence 'ΓΕΙΑ ΣΟΥ' (Hello You) in Greek script using a {color} color.", "hard"),
        ("Greek", "ΚΑΛΗΜΕΡΑ", "Create the word 'ΚΑΛΗΜΕΡΑ' (Good Morning) in Greek script using a {color} color.", "hard"),
        ("Greek", "ΕΙΡΗΝΗ", "Create the word 'ΕΙΡΗΝΗ' (Peace) in Greek script using a {color} color.", "hard"),
        ("Greek", "ΦΙΛΙΑ", "Create the word 'ΦΙΛΙΑ' (Friendship) in Greek script using a {color} color.", "hard"),
        # Arabic sentences (4 items)
        ("Arabic", "السلام عليكم", "Create the sentence 'السلام عليكم' (Peace Be Upon You) in Arabic script using a {color} color.", "hard"),
        ("Arabic", "صباح الخير", "Create the sentence 'صباح الخير' (Good Morning) in Arabic script using a {color} color.", "hard"),
        ("Arabic", "احلم كبير", "Create the sentence 'احلم كبير' (Dream Big) in Arabic script using a {color} color.", "hard"),
        ("Arabic", "كن قويا", "Create the sentence 'كن قويا' (Be Strong) in Arabic script using a {color} color.", "hard"),
        # Hebrew sentences (3 items)
        ("Hebrew", "בוקר טוב", "Create the sentence 'בוקר טוב' (Good Morning) in Hebrew script using a {color} color.", "hard"),
        ("Hebrew", "מזל טוב", "Create the sentence 'מזל טוב' (Congratulations) in Hebrew script using a {color} color.", "hard"),
        ("Hebrew", "תודה רבה", "Create the sentence 'תודה רבה' (Thank You Very Much) in Hebrew script using a {color} color.", "hard"),
        # Devanagari sentences (3 items)
        ("Devanagari", "शुभ प्रभात", "Create the sentence 'शुभ प्रभात' (Good Morning) in Devanagari script using a {color} color.", "hard"),
        ("Devanagari", "धन्यवाद", "Create the word 'धन्यवाद' (Thank You) in Devanagari script using a {color} color.", "hard"),
        ("Devanagari", "जय हिंद", "Create the sentence 'जय हिंद' (Victory to India) in Devanagari script using a {color} color.", "hard"),
        # Emoji sentences (8 items)
        ("Emoji", "😀🌍🚀", "Create the emoji sequence '😀🌍🚀' (Happy + Earth + Rocket) using a {color} color.", "hard"),
        ("Emoji", "🎨💻⭐", "Create the emoji sequence '🎨💻⭐' (Art + Computer + Star) using a {color} color.", "hard"),
        ("Emoji", "🤖🎭🌟", "Create the emoji sequence '🤖🎭🌟' (Robot + Theater + Star) using a {color} color.", "hard"),
        ("Emoji", "🏠🌳☀️", "Create the emoji sequence '🏠🌳☀️' (House + Tree + Sun) using a {color} color.", "hard"),
        ("Emoji", "🎮🎯🏆", "Create the emoji sequence '🎮🎯🏆' (Game + Target + Trophy) using a {color} color.", "hard"),
        ("Emoji", "🌈⭐💫", "Create the emoji sequence '🌈⭐💫' (Rainbow + Star + Sparkles) using a {color} color.", "hard"),
        ("Emoji", "🎵🎶🎹", "Create the emoji sequence '🎵🎶🎹' (Music Notes + Piano) using a {color} color.", "hard"),
        ("Emoji", "🌸🦋🌺", "Create the emoji sequence '🌸🦋🌺' (Flowers + Butterfly) using a {color} color.", "hard"),
    ]

    # Sample without replacement to ensure uniqueness
    selected_sentences = random.sample(writing_sentences, min(60, len(writing_sentences)))

    for i, (script, sentence, prompt_template, difficulty) in enumerate(selected_sentences):
        color = random.choice(colors)
        # Apply correct article for the color
        color_with_article = with_article(color)
        # Replace "a {color}" pattern with correct article
        prompt = prompt_template.replace("a {color}", "{color_with_article}").format(
            color=color, color_with_article=color_with_article
        )

        tasks.append({
            "id": f"artistic_writing_sentences_{i+1}",
            "category": "artistic_composition",
            "subcategory": "writing_systems_sentences",
            "script": script,
            "sentence": sentence,
            "difficulty": difficulty,
            "prompt": prompt
        })

    return tasks


# Generate all tasks
all_tasks = generate_all_tasks()

# Save to JSON file
with open('voxelcodebench_final_tasks_new.json', 'w') as f:
    json.dump(all_tasks, indent=2, fp=f)

# Generate statistics
print(f"✅ Generated {len(all_tasks)} tasks total\n")

print("="*70)
print("TASK DISTRIBUTION BY MAIN CATEGORY")
print("="*70)

main_categories = {}
for task in all_tasks:
    cat = task['category']
    main_categories[cat] = main_categories.get(cat, 0) + 1

for cat, count in sorted(main_categories.items()):
    print(f"{cat.upper().replace('_', ' ')}: {count} tasks")

print("\n" + "="*70)
print("DETAILED TASK DISTRIBUTION BY SUBCATEGORY")
print("="*70)

# Group by main category
by_main_cat = {}
for task in all_tasks:
    main_cat = task['category']
    subcat = task['subcategory']
    if main_cat not in by_main_cat:
        by_main_cat[main_cat] = {}
    by_main_cat[main_cat][subcat] = by_main_cat[main_cat].get(subcat, 0) + 1

for main_cat in sorted(by_main_cat.keys()):
    print(f"\n{main_cat.upper().replace('_', ' ')}:")
    for subcat, count in sorted(by_main_cat[main_cat].items()):
        print(f"  • {subcat.replace('_', ' ')}: {count} tasks")

print("\n" + "="*70)
print("DIFFICULTY DISTRIBUTION")
print("="*70)

difficulties = {}
for task in all_tasks:
    diff = task['difficulty']
    difficulties[diff] = difficulties.get(diff, 0) + 1

for diff, count in sorted(difficulties.items()):
    print(f"{diff.upper()}: {count} tasks ({count/len(all_tasks)*100:.1f}%)")

print("\n" + "="*70)
print("SAMPLE TASKS FROM EACH SUBCATEGORY")
print("="*70)

seen_subcategories = set()
for task in all_tasks:
    subcat_key = f"{task['category']}_{task['subcategory']}"
    if subcat_key not in seen_subcategories:
        print(f"\n📌 {task['category'].replace('_', ' ').upper()} > {task['subcategory'].replace('_', ' ')}")
        print(f"   [{task['difficulty'].upper()}] {task['prompt'][:85]}...")
        seen_subcategories.add(subcat_key)

print("\n" + "="*70)
print(f"✅ All tasks saved to: voxelcodebench_final_tasks.json")
print("="*70)
