import json
import random

random.seed(42)

def normalise(val1, val2):
    return 40 * random.randint(val1, val2)

def generate_all_tasks():
    """Generate comprehensive VoxelCodeBench tasks with all categories as subcategories"""
    tasks = []
    
    # Color and material options (use one OR the other, not both)
    colors = ['Blue', 'White', 'Red', 'Chartreuse', 'Orange', 'Rose', 'Teal', 'Black']
    materials = [None, 'Gravel', 'Gold', 'Copper', 'Muddy Leaves', 'Wooden Floor', 'Gravel', 'Bark', 'Black Metal', 'Metallic Blue', 'Grass', 'Grass', 'Grass', 'Ice', 'Pavement', 'Stone 1', 'Stone 2', 'Stone 3', 'Grey Tile', 'Red Tile', 'Green Tile', 'Wall 1', 'Brick', 'Wall 3', 'Wooden Floor 1', 'Sand', 'Glass']

    # Expanded shape list for single objects
    basic_shapes = [
        "sphere", "cube", "cylinder", "cone", "torus", "pyramid",
        "ellipsoid", "octahedron", "dodecahedron", "icosahedron",
        "prism", "tetrahedron", "capsule", "pipe", "plane",
        "cuboid", "hollowcylinder"
    ]
    
    # ========================================
    # SYMBOLIC REASONING (400 tasks)
    # Basic API comprehension, coordinate mapping, primitive placement
    # ========================================
    
    # 1. SYMBOLIC: Discrete Placement (60 tasks)
    for i in range(60):
        # Randomly choose color OR material
        use_color = random.choice([True, False])
        
        if i < 35:  # Easy: single voxel
            x, y, z = normalise(-20, 20), normalise(-20, 20), normalise(0, 20)
            
            if use_color:
                color = random.choice(colors)
                prompt = f"Place a {color} cube at position ({x}, {y}, {z})."
            else:
                material = random.choice(materials)
                if material is not None:
                    prompt = f"Place a cube with {material} material at position ({x}, {y}, {z})."
                else:
                    prompt = f"Place a cube at position ({x}, {y}, {z})."
            
            tasks.append({
                "id": f"symbolic_discrete_{i+1}",
                "category": "symbolic_reasoning",
                "subcategory": "discrete_placement",
                "difficulty": "easy",
                "prompt": prompt
            })
        elif i < 50:  # Medium: 2-3 voxels
            num_voxels = random.randint(2, 3)
            voxel_specs = []
            for _ in range(num_voxels):
                x, y, z = normalise(-15, 15), normalise(-15, 15), normalise(0, 15)
                if use_color:
                    color = random.choice(colors)
                    voxel_specs.append(f"a {color} cube at ({x}, {y}, {z})")
                else:
                    material = random.choice(materials)
                    if material is not None:
                        voxel_specs.append(f"a {material} cube at ({x}, {y}, {z})")
                    else:
                        voxel_specs.append(f"a cube at ({x}, {y}, {z})")
            
            tasks.append({
                "id": f"symbolic_discrete_{i+1}",
                "category": "symbolic_reasoning",
                "subcategory": "discrete_placement",
                "difficulty": "medium",
                "prompt": f"Place {', '.join(voxel_specs[:-1])}, and {voxel_specs[-1]}."
            })
        else:  # Hard: 4-5 voxels forming a simple pattern
            num_voxels = random.randint(4, 5)
            base_x, base_y, base_z = normalise(-10, 10), normalise(-10, 10), normalise(0, 10)
            direction = random.choice(["X", "Y", "Z"])
            
            if use_color:
                color = random.choice(colors)
                prompt = f"Create a line of {num_voxels} {color} cubes starting at position ({base_x}, {base_y}, {base_z}) extending along the positive {direction}-axis."
            else:
                material = random.choice(materials)
                if material is not None:
                    prompt = f"Create a line of {num_voxels} {material} cubes starting at position ({base_x}, {base_y}, {base_z}) extending along the positive {direction}-axis."
                else:
                    prompt = f"Create a line of {num_voxels} cubes starting at position ({base_x}, {base_y}, {base_z}) extending along the positive {direction}-axis."
            
            tasks.append({
                "id": f"symbolic_discrete_{i+1}",
                "category": "symbolic_reasoning",
                "subcategory": "discrete_placement",
                "difficulty": "hard",
                "prompt": prompt
            })
    
    # 2. SYMBOLIC: Pattern Reconstruction (60 tasks)
    patterns = [
        ("3x3 grid", "easy"),
        ("5x5 grid", "medium"),
        ("3x3x3 cube outline", "hard"),
        ("4x4 checkerboard", "medium"),
        ("diagonal line from (-3,-3,0) to (3,3,0)", "easy"),
        ("plus sign (+) centered at origin", "easy"),
        ("cross (X) pattern", "medium"),
        ("square outline 5x5", "easy"),
        ("triangle pattern", "medium"),
        ("diamond shape", "medium"),
        ("letter T", "easy"),
        ("letter L", "easy"),
        ("letter H", "hard"),
        ("letter E", "medium"),
        ("letter F", "medium"),
        ("letter I (vertical line)", "easy"),
        ("letter O (square outline)", "easy"),
        ("letter U", "medium"),
        ("number 0", "medium"),
        ("number 1", "easy"),
        ("number 2", "hard"),
        ("number 3", "hard"),
        ("number 4", "hard"),
        ("number 5", "hard"),
        ("number 8", "hard"),
    ]
    
    for i in range(60):
        pattern_desc, difficulty = random.choice(patterns)
        use_color = random.choice([True, False])
        y_pos = normalise(-5, 5)
        
        if use_color:
            color = random.choice(colors)
            prompt = f"Create a {pattern_desc} pattern using {color} voxels at Y={y_pos}."
        else:
            material = random.choice(materials)
            if material is not None:
                prompt = f"Create a {pattern_desc} pattern using {material} at Y={y_pos}."
            else:
                prompt = f"Create a {pattern_desc} pattern at Y={y_pos}."
        
        tasks.append({
            "id": f"symbolic_pattern_{i+1}",
            "category": "symbolic_reasoning",
            "subcategory": "pattern_reconstruction",
            "difficulty": difficulty,
            "prompt": prompt
        })
    
    # 3. SYMBOLIC: Single 3D Object Shape (100 tasks)
    # Testing understanding of individual geometric primitives with attributes
    for i in range(100):
        shape = random.choice(basic_shapes)
        use_color = random.choice([True, False])
        x, y, z = normalise(-15, 15), normalise(-15, 15), normalise(0, 15)
        rotation_axis = random.choice(['x', 'y', 'z'])
        rotation_angle = random.choice([0, 45, 90, 135, 180])
        
        # Get color or material
        if use_color:
            attribute = random.choice(colors)
            attr_phrase = f"{attribute}"
        else:
            attribute = random.choice(materials)
            if material is not None:
                attr_phrase = f"with {attribute} material"
            else:
                attr_phrase = ""
        
        if shape in ["sphere", "ellipsoid"]:
            radius = normalise(2, 10)
            if rotation_angle == 0:
                prompt = f"Create a {attr_phrase} {shape}, radius {radius}, centered at position ({x}, {y}, {z})."
            else:
                prompt = f"Create a {attr_phrase} {shape}, radius {radius}, centered at position ({x}, {y}, {z}), rotated {rotation_angle} degrees around the {rotation_axis}-axis."
            difficulty = "easy"
        elif shape == "cube":
            size = normalise(2, 15)
            if rotation_angle == 0:
                prompt = f"Create a {attr_phrase} cube, side length {size}, centered at position ({x}, {y}, {z})."
            else:
                prompt = f"Create a {attr_phrase} cube, side length {size}, at position ({x}, {y}, {z}), rotated {rotation_angle}° around {rotation_axis}-axis."
            difficulty = "easy"
        elif shape in ["cylinder", "cone", "hollowcylinder"]:
            radius = normalise(2, 8)
            height = normalise(3, 15)
            prompt = f"Create a {attr_phrase} {shape}, radius {radius}, height {height}, at position ({x}, {y}, {z})."
            difficulty = "easy"
        elif shape == "torus":
            major_r = normalise(5, 12)
            minor_r = normalise(1, 4)
            prompt = f"Create a {attr_phrase} {shape}, major radius {major_r}, minor radius {minor_r}, at position ({x}, {y}, {z})."
            difficulty = "medium"
        elif shape == "pyramid":
            base = normalise(4, 12)
            height = normalise(4, 15)
            prompt = f"Create a {attr_phrase} {shape}, base size {base}, height {height}, at position ({x}, {y}, {z})."
            difficulty = "medium"
        else:
            size = normalise(3, 12)
            prompt = f"Create a {attr_phrase} {shape}, size {size}, at position ({x}, {y}, {z})."
            difficulty = "medium"
        
        tasks.append({
            "id": f"symbolic_single_shape_{i+1}",
            "category": "symbolic_reasoning",
            "subcategory": "single_3d_object_shape",
            "shape": shape,
            "difficulty": difficulty,
            "prompt": prompt
        })
    
    # 4. SYMBOLIC: Multiple 3D Object Shapes (100 tasks)
    # Understanding multiple shapes together
    shapes_for_multiple = [
        "hollow cylinder", "torus", "rectangle", "cube", "sphere", 
        "ellipsoid", "pyramid", "plane", "cylinder", "cone"
    ]
    
    for i in range(100):
        num_objects = normalise(2, 4)
        selected_shapes = random.sample(shapes_for_multiple, min(num_objects, len(shapes_for_multiple)))
        use_color = random.choice([True, False])
        
        if i < 50:  # Easy: just listing objects
            shape_specs = []
            for shape in selected_shapes:
                size = normalise(3, 10)
                x = normalise(-20, 20)
                y = normalise(-10, 10)
                z = normalise(0, 20)
                
                if use_color:
                    attr = random.choice(colors)
                    shape_specs.append(f"a {attr} {shape.lower()} (size {size}) at ({x}, {y}, {z})")
                else:
                    attr = random.choice(materials)
                    shape_specs.append(f"a {attr} {shape.lower()} (size {size}) at ({x}, {y}, {z})")
            
            prompt = f"Create {', '.join(shape_specs[:-1])}, and {shape_specs[-1]}."
            difficulty = "easy"
        else:  # Medium/Hard: with relationships
            base_shape = selected_shapes[0]
            arrangements = ["next to", "on top of", "around", "in a line with"]
            arrangement = random.choice(arrangements)
            
            if use_color:
                base_attr = random.choice(colors)
                other_attr = random.choice(colors)
                prompt = f"Create a {base_attr} {base_shape.lower()} at the origin, then place {num_objects-1} {other_attr} {random.choice(selected_shapes[1:]).lower()}s {arrangement} it."
            else:
                base_attr = random.choice(materials[1:])
                other_attr = random.choice(materials[1:])
                prompt = f"Create a {base_attr} {base_shape.lower()} at the origin, then place {num_objects-1} {other_attr} {random.choice(selected_shapes[1:]).lower()}s {arrangement} it."
            
            difficulty = "medium" if i < 75 else "hard"
        
        tasks.append({
            "id": f"symbolic_multiple_shapes_{i+1}",
            "category": "symbolic_reasoning",
            "subcategory": "multiple_3d_object_shapes",
            "difficulty": difficulty,
            "prompt": prompt
        })
    
    # 5. SYMBOLIC: Simple Spatial Arrangements (80 tasks)
    arrangement_templates = [
        ("Two {shape1}s positioned {dist} units apart along the {axis}-axis", "easy", 2),
        ("Three {shape1}s in a horizontal line along the {axis}-axis, spaced {dist} units apart", "easy", 3),
        ("Four {shape1}s in a square formation with side length {dist}", "medium", 4),
        ("Five {shape1}s in a circular arrangement with radius {dist} at Y=0", "medium", 5),
        ("A vertical stack of {n} {shape1}s starting at the origin", "easy", None),
        ("Six {shape1}s arranged in a hexagon with radius {dist}", "hard", 6),
        ("Three {shape1}s forming an equilateral triangle with side length {dist}", "medium", 3),
        ("{n} {shape1}s arranged in a grid pattern at Y=0", "medium", None),
    ]
    
    for i in range(80):
        template, difficulty, count = random.choice(arrangement_templates)
        shape1 = random.choice(basic_shapes)
        use_color = random.choice([True, False])
        dist = normalise(5, 15)
        axis = random.choice(["X", "Y", "Z"])
        n = random.randint(3, 6) if count is None else count
        
        prompt = template.format(shape1=shape1, dist=dist, axis=axis, n=n)
        
        if use_color:
            attr = random.choice(colors)
            prompt = f"Create {prompt} using {attr} color."
        else:
            attr = random.choice(materials)
            if material is not None:
                prompt = f"Create {prompt} using {attr} material."
            else:
                prompt = f"Create {prompt}."
        
        tasks.append({
            "id": f"symbolic_arrangement_{i+1}",
            "category": "symbolic_reasoning",
            "subcategory": "simple_spatial_arrangements",
            "difficulty": difficulty,
            "prompt": prompt
        })
    
    # ========================================
    # GEOMETRIC CONSTRUCTION (500 tasks)
    # Procedural generation, boolean operations, complex spatial reasoning
    # ========================================
    
    # 1. GEOMETRIC: Parameterized Primitives (125 tasks)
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
    
    for i in range(125):
        template, difficulty = random.choice(parametric_templates)
        use_color = random.choice([True, False])
        
        params = {
            'r': normalise(4, 12),
            'r1': normalise(6, 15),
            'r2': normalise(2, 8),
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
            prompt = f"Create a {template.format(**params)} using {attr} color."
        else:
            attr = random.choice(materials)
            if attr is not None:
                prompt = f"Create a {template.format(**params)} using {attr} material."
            else:
                prompt = f"Create a {template.format(**params)}."
        
        tasks.append({
            "id": f"geometric_parametric_{i+1}",
            "category": "geometric_construction",
            "subcategory": "parameterized_primitives",
            "difficulty": difficulty,
            "prompt": prompt
        })
    
    # 2. GEOMETRIC: Geometry Operations (125 tasks)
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
    
    for i in range(125):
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
    
    # 3. GEOMETRIC: Iterative Construction (125 tasks)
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
    
    for i in range(125):
        template, difficulty = random.choice(iterative_templates)
        use_color = random.choice([True, False])
        
        params = {
            'n': normalise(5, 12),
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
            prompt = f"Build a {template.format(**params)} using {attr} color."
        else:
            attr = random.choice(materials)
            if attr is not None:
                prompt = f"Build a {template.format(**params)} using {attr} material."
            else:
                prompt = f"Build a {template.format(**params)}."
        
        tasks.append({
            "id": f"geometric_iterative_{i+1}",
            "category": "geometric_construction",
            "subcategory": "iterative_construction",
            "difficulty": difficulty,
            "prompt": prompt
        })
    
    # 4. GEOMETRIC: Surface Generation (125 tasks)
    surface_templates = [
        ("smooth sphere (radius {r}) with {n} smoothing iterations", "easy"),
        ("organic blob: sphere (radius {r}) with {n} random protrusions, smoothed", "medium"),
        ("terrain surface: {w}x{d} grid with wave height variation (amplitude {a})", "hard"),
        ("smooth torus (major {r1}, minor {r2}) with {n} smoothing iterations", "medium"),
        ("bumpy sphere: sphere (radius {r}) with random height variation", "medium"),
        ("terrain with {n} peaks of varying heights", "hard"),
        ("flowing surface: parametric wave pattern {w}x{d} grid", "hard"),
    ]
    
    for i in range(125):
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
            prompt = f"Generate a {template.format(**params)} using {attr} color."
        else:
            attr = random.choice(materials)
            prompt = f"Generate a {template.format(**params)} using {attr} material."
        
        tasks.append({
            "id": f"geometric_surface_{i+1}",
            "category": "geometric_construction",
            "subcategory": "surface_generation",
            "difficulty": difficulty,
            "prompt": prompt
        })
    
    # ========================================
    # ARTISTIC COMPOSITION (300 tasks)
    # Creative spatial reasoning, world knowledge, aesthetic judgment
    # ========================================
    
    # For artistic tasks, we'll primarily use colors (more natural for art)
    # but occasionally use materials for variety
    
    # 1. ARTISTIC: Everyday Objects (70 tasks)
    everyday_objects = [
        # Furniture
        ("chair", "chair with seat, backrest, and legs", "medium"),
        ("table", "table with flat top and legs", "easy"),
        ("desk", "desk with drawers", "medium"),
        ("sofa", "sofa/couch with armrests", "hard"),
        ("bed", "bed with frame and headboard", "medium"),
        ("bookshelf", "bookshelf with multiple shelves", "medium"),
        ("lamp", "table lamp with base and shade", "medium"),
        ("stool", "simple stool", "easy"),
        ("cabinet", "storage cabinet", "medium"),
        ("wardrobe", "wardrobe/closet", "hard"),
        
        # Kitchen items
        ("cup", "cup or mug with handle", "easy"),
        ("bowl", "bowl", "easy"),
        ("plate", "plate", "easy"),
        ("spoon", "spoon", "medium"),
        ("fork", "fork with prongs", "medium"),
        ("knife", "knife with blade and handle", "medium"),
        ("teapot", "teapot with spout and handle", "hard"),
        ("bottle", "bottle", "easy"),
        ("wine glass", "wine glass with stem", "medium"),
        ("cooking pot", "cooking pot with handles", "medium"),
        
        # Electronics
        ("computer", "desktop computer with monitor and keyboard", "hard"),
        ("laptop", "laptop computer", "medium"),
        ("smartphone", "smartphone", "easy"),
        ("tablet", "tablet device", "easy"),
        ("keyboard", "computer keyboard", "medium"),
        ("mouse", "computer mouse", "easy"),
        ("headphones", "headphones", "medium"),
        ("speaker", "speaker", "easy"),
        ("camera", "camera", "hard"),
        ("television", "TV/monitor", "medium"),
        ("microphone", "microphone", "medium"),
        ("game controller", "video game controller", "medium"),
        
        # Tools & misc
        ("hammer", "hammer with head and handle", "medium"),
        ("screwdriver", "screwdriver", "easy"),
        ("wrench", "wrench", "medium"),
        ("scissors", "scissors", "hard"),
        ("pencil", "pencil", "easy"),
        ("pen", "pen", "easy"),
        ("book", "book", "easy"),
        ("box", "cardboard box", "easy"),
        ("backpack", "backpack", "hard"),
        ("umbrella", "umbrella", "hard"),
        ("clock", "wall clock with hands", "medium"),
        ("hourglass", "hourglass timer", "medium"),
        ("gear", "mechanical gear", "hard"),
        ("key", "key", "medium"),
        ("lock", "padlock", "medium"),
        ("trophy", "trophy cup", "medium"),
        ("crown", "crown with jewels", "hard"),
        ("dice", "6-sided die with dots", "easy"),
        ("chess piece", "chess piece (pawn, knight, etc.)", "medium"),
        ("guitar", "acoustic guitar", "hard"),
        ("drum", "drum", "medium"),
        ("violin", "violin with bow", "hard"),
        ("trumpet", "trumpet", "hard"),
        ("basketball", "basketball", "easy"),
        ("football", "American football", "medium"),
        ("tennis racket", "tennis racket", "medium"),
    ]
    
    for i in range(70):
        obj_type, obj_desc, difficulty = random.choice(everyday_objects)
        use_color = random.choice([True, True, True, False])  # 75% color, 25% material
        
        if use_color:
            attr = random.choice(colors)
            prompt = f"Create a {attr} {obj_desc}."
        else:
            attr = random.choice(materials)
            prompt = f"Create a {obj_desc} made of {attr}."
        
        tasks.append({
            "id": f"artistic_object_{i+1}",
            "category": "artistic_composition",
            "subcategory": "everyday_objects",
            "object_type": obj_type,
            "difficulty": difficulty,
            "prompt": prompt
        })
    
    # 2. ARTISTIC: Animals (40 tasks)
    animals = [
        ("dog", "dog", "medium"),
        ("cat", "cat", "medium"),
        ("rabbit", "rabbit", "medium"),
        ("elephant", "elephant with trunk and large ears", "hard"),
        ("horse", "horse", "hard"),
        ("bird", "bird with wings", "medium"),
        ("fish", "fish", "easy"),
        ("butterfly", "butterfly with wings", "medium"),
        ("snake", "snake", "easy"),
        ("turtle", "turtle with shell", "medium"),
        ("frog", "frog", "medium"),
        ("dinosaur", "dinosaur (T-Rex style)", "hard"),
        ("dragon", "dragon with wings", "hard"),
        ("bear", "bear", "hard"),
        ("lion", "lion with mane", "hard"),
        ("giraffe", "giraffe with long neck", "hard"),
        ("penguin", "penguin", "medium"),
        ("owl", "owl", "medium"),
        ("spider", "spider with 8 legs", "medium"),
        ("crab", "crab with claws", "medium"),
        ("dolphin", "dolphin", "medium"),
        ("shark", "shark", "medium"),
        ("octopus", "octopus with tentacles", "hard"),
        ("bee", "bee", "medium"),
        ("ant", "ant", "easy"),
        ("ladybug", "ladybug", "easy"),
        ("squirrel", "squirrel", "medium"),
        ("deer", "deer with antlers", "hard"),
        ("whale", "whale", "hard"),
        ("crocodile", "crocodile", "hard"),
    ]
    
    poses = ["standing", "sitting", "lying down", "walking", "running", "jumping"]
    
    for i in range(40):
        animal_type, animal_desc, difficulty = random.choice(animals)
        color = random.choice(colors[:8])  # Use only colors for animals
        
        if i < 20:
            prompt = f"Create a simple geometric representation of a {color} {animal_desc}."
        else:
            pose = random.choice(poses)
            prompt = f"Create a {color} {animal_desc} in a {pose} pose using basic geometric shapes."
        
        tasks.append({
            "id": f"artistic_animal_{i+1}",
            "category": "artistic_composition",
            "subcategory": "animals",
            "animal_type": animal_type,
            "difficulty": difficulty,
            "prompt": prompt
        })
    
    # 3. ARTISTIC: Vehicles (40 tasks)
    vehicles = [
        ("car", "car with body, 4 wheels, windows", "medium"),
        ("truck", "pickup truck", "medium"),
        ("bus", "bus", "hard"),
        ("van", "van", "medium"),
        ("bicycle", "bicycle with 2 wheels", "medium"),
        ("motorcycle", "motorcycle", "medium"),
        ("scooter", "scooter", "easy"),
        ("airplane", "airplane with wings and tail", "hard"),
        ("helicopter", "helicopter with rotor blades", "hard"),
        ("jet", "fighter jet", "hard"),
        ("boat", "boat/ship", "medium"),
        ("sailboat", "sailboat with sail", "hard"),
        ("submarine", "submarine", "medium"),
        ("yacht", "yacht", "hard"),
        ("train", "train with locomotive and cars", "hard"),
        ("spaceship", "spaceship/rocket", "hard"),
        ("UFO", "flying saucer UFO", "medium"),
        ("hot air balloon", "hot air balloon", "medium"),
        ("tank", "military tank", "hard"),
        ("tractor", "tractor", "medium"),
        ("ambulance", "ambulance", "medium"),
        ("fire truck", "fire truck with ladder", "hard"),
        ("police car", "police car", "medium"),
        ("race car", "race car", "hard"),
    ]
    
    for i in range(40):
        vehicle_type, vehicle_desc, difficulty = random.choice(vehicles)
        color = random.choice(colors)  # Use only colors for vehicles
        
        prompt = f"Create a {color} {vehicle_desc}."
        
        tasks.append({
            "id": f"artistic_vehicle_{i+1}",
            "category": "artistic_composition",
            "subcategory": "vehicles",
            "vehicle_type": vehicle_type,
            "difficulty": difficulty,
            "prompt": prompt
        })
    
    # 4. ARTISTIC: Housing & Buildings (40 tasks)
    structures = [
        ("house", "simple house with walls, roof, door, and windows", "medium"),
        ("cottage", "small cottage", "medium"),
        ("mansion", "large mansion with multiple floors", "hard"),
        ("castle", "medieval castle with towers and walls", "hard"),
        ("tower", "tall tower", "medium"),
        ("lighthouse", "lighthouse with light chamber", "hard"),
        ("windmill", "windmill with rotating blades", "hard"),
        ("bridge", "bridge connecting two points", "hard"),
        ("arch", "architectural arch", "medium"),
        ("pyramid", "Egyptian-style pyramid", "medium"),
        ("temple", "temple with columns", "hard"),
        ("church", "church with steeple", "hard"),
        ("mosque", "mosque with dome and minaret", "hard"),
        ("pagoda", "Asian pagoda with multiple tiers", "hard"),
        ("skyscraper", "modern skyscraper", "hard"),
        ("barn", "barn", "medium"),
        ("shed", "storage shed", "easy"),
        ("garage", "garage", "medium"),
        ("fence", "fence section", "easy"),
        ("gate", "gate", "medium"),
        ("well", "water well", "medium"),
        ("fountain", "decorative fountain", "hard"),
        ("gazebo", "gazebo", "medium"),
        ("treehouse", "treehouse", "hard"),
        ("igloo", "igloo", "medium"),
        ("tent", "camping tent", "easy"),
        ("hut", "simple hut", "easy"),
        ("greenhouse", "greenhouse", "medium"),
        ("watchtower", "watchtower", "medium"),
        ("fort", "fort with walls", "hard"),
    ]
    
    for i in range(40):
        struct_type, struct_desc, difficulty = random.choice(structures)
        use_color = random.choice([True, True, False])  # 67% color, 33% material
        
        if use_color:
            attr = random.choice(colors)
            prompt = f"Build a {attr} {struct_desc}."
        else:
            attr = random.choice(materials)
            if attr is not None:
                prompt = f"Build a {struct_desc} made of {attr}."
            else:
                prompt = f"Build a {struct_desc}."
        
        tasks.append({
            "id": f"artistic_housing_{i+1}",
            "category": "artistic_composition",
            "subcategory": "housing_and_buildings",
            "structure_type": struct_type,
            "difficulty": difficulty,
            "prompt": prompt
        })
    
    # 5. ARTISTIC: Natural Forms (40 tasks)
    natural_forms = [
        ("tree", "tree with trunk and foliage", "medium"),
        ("pine tree", "pine/evergreen tree with conical shape", "medium"),
        ("palm tree", "palm tree with fronds", "hard"),
        ("oak tree", "oak tree with broad canopy", "medium"),
        ("willow tree", "weeping willow tree", "hard"),
        ("flower", "flower with petals and stem", "medium"),
        ("rose", "rose flower", "hard"),
        ("sunflower", "sunflower", "medium"),
        ("tulip", "tulip", "medium"),
        ("daisy", "daisy", "easy"),
        ("mushroom", "mushroom with cap and stem", "easy"),
        ("cactus", "cactus with spines", "medium"),
        ("bush", "bush/shrub", "easy"),
        ("grass patch", "patch of grass", "easy"),
        ("rock", "rock/boulder", "easy"),
        ("mountain", "mountain", "medium"),
        ("volcano", "volcano with crater", "medium"),
        ("cloud", "cloud", "easy"),
        ("sun", "sun with rays", "easy"),
        ("moon", "crescent moon", "easy"),
        ("star", "5-pointed star", "easy"),
        ("planet", "planet (Earth-like or Saturn-like)", "medium"),
        ("waterfall", "waterfall", "hard"),
        ("river", "flowing river", "medium"),
        ("island", "small island", "medium"),
        ("cave", "cave entrance", "medium"),
        ("crystal", "crystal formation", "medium"),
        ("coral", "coral reef", "hard"),
        ("seashell", "seashell", "medium"),
        ("snowflake", "snowflake pattern", "hard"),
    ]
    
    for i in range(40):
        form_type, form_desc, difficulty = random.choice(natural_forms)
        
        # Natural colors
        natural_colors = {
            "tree": ["green", "brown"],
            "flower": ["red", "yellow", "purple", "white"],
            "rock": ["gray", "brown"],
            "cloud": ["white", "gray"],
            "sun": ["yellow", "orange"],
        }
        
        color_choices = natural_colors.get(form_type.split()[0], colors)
        color = random.choice(color_choices)
        
        prompt = f"Create a {color} {form_desc}."
        
        tasks.append({
            "id": f"artistic_natural_{i+1}",
            "category": "artistic_composition",
            "subcategory": "natural_forms",
            "form_type": form_type,
            "difficulty": difficulty,
            "prompt": prompt
        })
    
    # 6. ARTISTIC: Fruits (30 tasks)
    fruits = [
        ("apple", "apple", "easy"),
        ("banana", "banana with curved shape", "easy"),
        ("avocado", "avocado", "medium"),
        ("pineapple", "pineapple with spiky leaves and textured surface", "hard"),
        ("fig", "fig with teardrop shape", "medium"),
        ("orange", "orange", "easy"),
        ("lemon", "lemon", "easy"),
        ("strawberry", "strawberry with seeds", "medium"),
        ("grape bunch", "bunch of grapes", "hard"),
        ("watermelon", "watermelon slice", "medium"),
        ("pear", "pear", "easy"),
        ("cherry", "cherry with stem", "easy"),
        ("peach", "peach", "medium"),
        ("coconut", "coconut", "medium"),
        ("kiwi", "kiwi", "easy"),
    ]
    
    for i in range(30):
        fruit_type, fruit_desc, difficulty = random.choice(fruits)
        
        fruit_colors = {
            "apple": ["red", "green", "yellow"],
            "banana": ["yellow"],
            "avocado": ["green"],
            "pineapple": ["yellow"],
            "fig": ["purple", "brown"],
            "orange": ["orange"],
            "lemon": ["yellow"],
            "strawberry": ["red"],
            "grape bunch": ["purple", "green"],
            "watermelon": ["green", "red"],
            "pear": ["green", "yellow"],
            "cherry": ["red"],
            "peach": ["orange"],
            "coconut": ["brown"],
            "kiwi": ["brown", "green"],
        }
        
        color = random.choice(fruit_colors.get(fruit_type, ["green", "red", "yellow"]))
        
        if i < 15:
            prompt = f"Create a {color} {fruit_desc}."
        else:
            prompt = f"Create a realistic {color} {fruit_desc}."
        
        tasks.append({
            "id": f"artistic_fruit_{i+1}",
            "category": "artistic_composition",
            "subcategory": "fruits",
            "fruit_type": fruit_type,
            "difficulty": difficulty,
            "prompt": prompt
        })
    
    # 7. ARTISTIC: Writing Systems - Words (L1) (20 tasks)
    writing_systems = [
        "Latin", "Chinese", "Arabic", "Devanagari", "Bengali", 
        "Cyrillic", "Kana", "Hangul", "Thai", "Hebrew",
        "Greek", "Emoji"
    ]
    
    simple_words = {
        "Latin": ["HELLO", "WORLD", "CODE", "AI", "VOXEL", "ART", "BOX", "CUBE"],
        "Chinese": ["你好", "世界", "代码", "艺术"],
        "Arabic": ["مرحبا", "عالم", "فن"],
        "Devanagari": ["नमस्ते", "दुनिया", "कला"],
        "Cyrillic": ["ПРИВЕТ", "МИР", "КОД"],
        "Greek": ["ΓΕΙΑ", "ΚΟΣΜΟΣ"],
        "Emoji": ["😀🌍", "🚀⭐", "🎨🎭", "💻🤖"],
    }
    
    for i in range(20):
        script = random.choice(writing_systems)
        color = random.choice(colors)  # Only use colors for text
        
        if script in simple_words:
            word = random.choice(simple_words[script])
            prompt = f"Create the word '{word}' in {script} script using {color} voxels arranged in 3D space."
        else:
            word = random.choice(["HELLO", "HI", "ART", "CODE"])
            prompt = f"Create the word '{word}' using {script} characters/script in {color} voxels."
        
        tasks.append({
            "id": f"artistic_writing_words_{i+1}",
            "category": "artistic_composition",
            "subcategory": "writing_systems_words",
            "script": script,
            "difficulty": "medium",
            "prompt": prompt
        })
    
    # 8. ARTISTIC: Writing Systems - Sentences (L2) (20 tasks)
    sentences = {
        "Latin": ["HELLO WORLD", "CODE AI", "VOXEL ART", "HELLO FRIEND"],
        "Chinese": ["你好世界", "人工智能", "三维艺术"],
        "Cyrillic": ["ПРИВЕТ МИР", "КОД ИИ"],
        "Emoji": ["😀🌍🚀", "🎨💻⭐", "🤖🎭🌟"],
    }
    
    for i in range(20):
        script = random.choice(list(sentences.keys()))
        color = random.choice(colors)  # Only use colors for text
        
        sentence = random.choice(sentences[script])
        prompt = f"Create the sentence '{sentence}' in {script} using {color} voxels arranged in 3D space with proper spacing between words."
        
        tasks.append({
            "id": f"artistic_writing_sentences_{i+1}",
            "category": "artistic_composition",
            "subcategory": "writing_systems_sentences",
            "script": script,
            "difficulty": "hard",
            "prompt": prompt
        })
    
    return tasks


# Generate all tasks
all_tasks = generate_all_tasks()

# Save to JSON file
with open('voxelcodebench_final_tasks.json', 'w') as f:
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