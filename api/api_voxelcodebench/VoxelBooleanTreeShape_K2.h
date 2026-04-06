// Function definitions using the Voxel Plugin 2.0.
// https://voxelplugin.com/

#pragma once

#include "VoxelMinimal.h"
#include "VoxelBooleanTreeShape.h"
#include "VoxelShapeStampRef.h"
#include "VoxelStampBlueprintFunctionLibrary.h"
#include "Shape/VoxelSphereShape.h"
#include "Shape/VoxelCubeShape.h"
#include "Shape/VoxelCylinderShape.h"
#include "Shape/VoxelEllipsoidShape.h"
#include "Shape/VoxelConvexHullShape.h"
#include "Shape/VoxelHollowCylinderShape.h"
#include "Shape/VoxelRoadShape.h"
#include "Shape/VoxelSlopeShape.h"
#include "Shape/VoxelTorusShape.h"
#include "Shape/VoxelPyramidShape.h"
#include "Shape/VoxelPlaneShape.h"
#include "Shape/VoxelHouseShape.h"
#include "Shape/VoxelPipeShape.h"
#include "Shape/VoxelPipeShape_v2.h"
#include "Shape/VoxelQuadrangleShape.h"
#include "Shape/VoxelSurfaceShape.h"
#include "Shape/VoxelMeshShape.h"
#include "Shape/VoxelHermiteCurveShape.h"
#include "Shape/VoxelLabelShape.h"
#include "Shape/VoxelMobiusShape.h"
#include "VoxelBooleanTreeShape_K2.generated.h"

UCLASS()
class VOXEL_API UVoxelBooleanTreeShape_K2 : public UVoxelStampBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	// === Make Shape Nodes ===
	
	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Sphere Node", meta = (Keywords = "Create, Shape, Node"))
	static FVoxelBooleanTreeNode MakeSphereNode(
		UPARAM(meta = (DisplayName = "Radius")) float Radius,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Cube Node", meta = (Keywords = "Create, Shape, Node, Box"))
	static FVoxelBooleanTreeNode MakeCubeNode(
		UPARAM(meta = (DisplayName = "Size")) const FVector& Size,
		UPARAM(meta = (DisplayName = "Roundness")) float Roundness,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Cylinder Node", meta = (Keywords = "Create, Shape, Node"))
	static FVoxelBooleanTreeNode MakeCylinderNode(
		UPARAM(meta = (DisplayName = "Radius")) float Radius,
		UPARAM(meta = (DisplayName = "Half Height")) float HalfHeight,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Ellipsoid Node", meta = (Keywords = "Create, Shape, Node, Ellipse, Oval"))
	static FVoxelBooleanTreeNode MakeEllipsoidNode(
		UPARAM(meta = (DisplayName = "Radius X")) float RadiusX,
		UPARAM(meta = (DisplayName = "Radius Y")) float RadiusY,
		UPARAM(meta = (DisplayName = "Radius Z")) float RadiusZ,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Convex Hull Node", meta = (Keywords = "Create, Shape, Node, Hull, Convex"))
	static FVoxelBooleanTreeNode MakeConvexHullNode(
		UPARAM(meta = (DisplayName = "Points")) const TArray<FVector>& Points,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Hollow Cylinder Node", meta = (Keywords = "Create, Shape, Node, Pipe, Tube, Hollow"))
	static FVoxelBooleanTreeNode MakeHollowCylinderNode(
		UPARAM(meta = (DisplayName = "Outer Radius")) float OuterRadius,
		UPARAM(meta = (DisplayName = "Wall Thickness")) float WallThickness,
		UPARAM(meta = (DisplayName = "Half Height")) float HalfHeight,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Road Node", meta = (Keywords = "Create, Shape, Node, Path, Street, Road"))
	static FVoxelBooleanTreeNode MakeRoadNode(
		UPARAM(meta = (DisplayName = "Center Points")) const TArray<FVector>& CenterPoints,
		UPARAM(meta = (DisplayName = "Road Width")) float RoadWidth,
		UPARAM(meta = (DisplayName = "Road Thickness")) float RoadThickness,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Slope Node", meta = (Keywords = "Create, Shape, Node, Ramp, Incline, Slope, Flyover, Slide"))
	static FVoxelBooleanTreeNode MakeSlopeNode(
		UPARAM(meta = (DisplayName = "Start Point")) const FVector& StartPoint,
		UPARAM(meta = (DisplayName = "End Point")) const FVector& EndPoint,
		UPARAM(meta = (DisplayName = "Slope Width")) float SlopeWidth,
		UPARAM(meta = (DisplayName = "Slope Thickness")) float SlopeThickness,
		UPARAM(meta = (DisplayName = "Vertical Curvature")) float Curvature,
		UPARAM(meta = (DisplayName = "Horizontal Curvature")) float HorizontalCurvature,
		UPARAM(meta = (DisplayName = "Twist Angle")) float TwistAngle,
		UPARAM(meta = (DisplayName = "Wall Height")) float WallHeight,
		UPARAM(meta = (DisplayName = "Wall Start Offset")) float WallStartOffset,
		UPARAM(meta = (DisplayName = "Wall End Offset")) float WallEndOffset,
		UPARAM(meta = (DisplayName = "Wall Side Mode")) int32 WallSideMode,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Torus Node", meta = (Keywords = "Create, Shape, Node, Donut, Ring, Torus"))
	static FVoxelBooleanTreeNode MakeTorusNode(
		UPARAM(meta = (DisplayName = "Major Radius")) float MajorRadius,
		UPARAM(meta = (DisplayName = "Minor Radius")) float MinorRadius,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Pyramid Node", meta = (Keywords = "Create, Shape, Node, Pyramid, Triangle"))
	static FVoxelBooleanTreeNode MakePyramidNode(
		UPARAM(meta = (DisplayName = "Base Size")) float BaseSize,
		UPARAM(meta = (DisplayName = "Height")) float Height,
		UPARAM(meta = (DisplayName = "Wall Thickness")) float WallThickness,
		UPARAM(meta = (DisplayName = "Has Base")) bool bHasBase,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Plane Node", meta = (Keywords = "Create, Shape, Node"))
	static FVoxelBooleanTreeNode MakePlaneNode(
		UPARAM(meta = (DisplayName = "Size")) const FVector2D& Size,
		UPARAM(meta = (DisplayName = "Height")) float Height,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make House Node", meta = (Keywords = "Create, Shape, Node, Building"))
	static FVoxelBooleanTreeNode MakeHouseNode(
		UPARAM(meta = (DisplayName = "Outer Size")) const FVector& OuterSize,
		UPARAM(meta = (DisplayName = "Inner Size")) const FVector& InnerSize,
		UPARAM(meta = (DisplayName = "Wall Thickness")) float WallThickness,
		UPARAM(meta = (DisplayName = "Roundness")) float Roundness,
		UPARAM(meta = (DisplayName = "Has Floor")) bool bHasFloor,
		UPARAM(meta = (DisplayName = "Has Roof")) bool bHasRoof,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Pipe Node", meta = (Keywords = "Create, Shape, Node, Pipe, Tube, Branch, Network"))
	static FVoxelBooleanTreeNode MakePipeNode(
		UPARAM(meta = (DisplayName = "Segments")) const TArray<FVoxelPipeSegment>& Segments,
		UPARAM(meta = (DisplayName = "Junction Smoothing Radius")) float JunctionSmoothingRadius,
		UPARAM(meta = (DisplayName = "Closed Ends")) bool bClosedEnds,
		UPARAM(meta = (DisplayName = "Smooth Connections")) bool bSmoothConnections,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Simple Pipe Node", meta = (Keywords = "Create, Shape, Node, Pipe, Tube, Simple"))
	static FVoxelBooleanTreeNode MakeSimplePipeNode(
		UPARAM(meta = (DisplayName = "Start Point")) const FVector& StartPoint,
		UPARAM(meta = (DisplayName = "End Point")) const FVector& EndPoint,
		UPARAM(meta = (DisplayName = "Outer Radius")) float OuterRadius,
		UPARAM(meta = (DisplayName = "Inner Radius")) float InnerRadius,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Pipe Node v2", meta = (Keywords = "Create, Shape, Node, Pipe, Tube, Branch, Network, Hollow"))
	static FVoxelBooleanTreeNode MakePipeNode_v2(
		UPARAM(meta = (DisplayName = "Segments")) const TArray<FVoxelPipeSegment_v2>& Segments,
		UPARAM(meta = (DisplayName = "Junction Radius")) float JunctionRadius,
		UPARAM(meta = (DisplayName = "Hollow")) bool bHollow,
		UPARAM(meta = (DisplayName = "Wall Thickness")) float WallThickness,
		UPARAM(meta = (DisplayName = "Smoothness")) float Smoothness,
		UPARAM(meta = (DisplayName = "Closed Ends")) bool bClosedEnds,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Simple Pipe Node v2", meta = (Keywords = "Create, Shape, Node, Pipe, Tube, Simple, Hollow"))
	static FVoxelBooleanTreeNode MakeSimplePipeNode_v2(
		UPARAM(meta = (DisplayName = "Start Point")) const FVector& StartPoint,
		UPARAM(meta = (DisplayName = "End Point")) const FVector& EndPoint,
		UPARAM(meta = (DisplayName = "Radius")) float Radius,
		UPARAM(meta = (DisplayName = "Hollow")) bool bHollow,
		UPARAM(meta = (DisplayName = "Wall Thickness")) float WallThickness,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	// Hermite Curve Nodes
	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Hermite Road Node", meta = (Keywords = "Create, Shape, Node, Hermite, Curve, Road, Path"))
	static FVoxelBooleanTreeNode MakeHermiteRoadNode(
		UPARAM(meta = (DisplayName = "Start Position")) const FVector& StartPosition,
		UPARAM(meta = (DisplayName = "Start Velocity")) const FVector& StartVelocity,
		UPARAM(meta = (DisplayName = "End Position")) const FVector& EndPosition,
		UPARAM(meta = (DisplayName = "End Velocity")) const FVector& EndVelocity,
		UPARAM(meta = (DisplayName = "Road Width")) float RoadWidth,
		UPARAM(meta = (DisplayName = "Road Thickness")) float RoadThickness,
		UPARAM(meta = (DisplayName = "Wall Height")) float WallHeight,
		UPARAM(meta = (DisplayName = "Wall Thickness")) float WallThickness,
		UPARAM(meta = (DisplayName = "Banking Angle")) float BankingAngle,
		UPARAM(meta = (DisplayName = "Num Segments")) int32 NumSegments,
		UPARAM(meta = (DisplayName = "Smoothness")) float Smoothness,
		UPARAM(meta = (DisplayName = "Sampling Density")) int32 SamplingDensity,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Hermite Pipe Node", meta = (Keywords = "Create, Shape, Node, Hermite, Curve, Pipe, Tube"))
	static FVoxelBooleanTreeNode MakeHermitePipeNode(
		UPARAM(meta = (DisplayName = "Start Position")) const FVector& StartPosition,
		UPARAM(meta = (DisplayName = "Start Velocity")) const FVector& StartVelocity,
		UPARAM(meta = (DisplayName = "End Position")) const FVector& EndPosition,
		UPARAM(meta = (DisplayName = "End Velocity")) const FVector& EndVelocity,
		UPARAM(meta = (DisplayName = "Outer Radius")) float PipeOuterRadius,
		UPARAM(meta = (DisplayName = "Inner Radius")) float PipeInnerRadius,
		UPARAM(meta = (DisplayName = "Closed Ends")) bool bClosedPipeEnds,
		UPARAM(meta = (DisplayName = "Num Segments")) int32 NumSegments,
		UPARAM(meta = (DisplayName = "Smoothness")) float Smoothness,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make B-Spline Curve Node", meta = (Keywords = "Create, Shape, Node, BSpline, Spline, Curve, Pipe, Tube"))
	static FVoxelBooleanTreeNode MakeBSplineCurveNode(
		UPARAM(meta = (DisplayName = "Control Points")) const TArray<FVector>& ControlPoints,
		UPARAM(meta = (DisplayName = "Outer Radius")) float OuterRadius,
		UPARAM(meta = (DisplayName = "Inner Radius")) float InnerRadius,
		UPARAM(meta = (DisplayName = "Degree")) int32 Degree,
		UPARAM(meta = (DisplayName = "Closed Curve")) bool bClosedCurve,
		UPARAM(meta = (DisplayName = "Closed Ends")) bool bClosedEnds,
		UPARAM(meta = (DisplayName = "Segments Per Span")) int32 SegmentsPerSpan,
		UPARAM(meta = (DisplayName = "Smoothness")) float Smoothness,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Mobius Strip Node", meta = (Keywords = "Create, Shape, Node, Mobius, Strip, Twisted, Band, Loop"))
	static FVoxelBooleanTreeNode MakeMobiusStripNode(
		UPARAM(meta = (DisplayName = "Curve Points")) const TArray<FVector>& CurvePoints,
		UPARAM(meta = (DisplayName = "Direction Vectors")) const TArray<FVector>& DirectionVectors,
		UPARAM(meta = (DisplayName = "Strip Width")) float StripWidth,
		UPARAM(meta = (DisplayName = "Strip Thickness")) float StripThickness,
		UPARAM(meta = (DisplayName = "Use Spline Interpolation")) bool bUseSplineInterpolation,
		UPARAM(meta = (DisplayName = "Closed Loop")) bool bClosedLoop,
		UPARAM(meta = (DisplayName = "Spline Tension")) float SplineTension,
		UPARAM(meta = (DisplayName = "Smoothness")) float Smoothness,
		UPARAM(meta = (DisplayName = "Sampling Density")) int32 SamplingDensity,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Quadrangle Node", meta = (Keywords = "Create, Shape, Node, Quad, Rectangle, Platform, Floor"))
	static FVoxelBooleanTreeNode MakeQuadrangleNode(
		UPARAM(meta = (DisplayName = "Corner 1")) const FVector& Corner1,
		UPARAM(meta = (DisplayName = "Corner 2")) const FVector& Corner2,
		UPARAM(meta = (DisplayName = "Corner 3")) const FVector& Corner3,
		UPARAM(meta = (DisplayName = "Corner 4")) const FVector& Corner4,
		UPARAM(meta = (DisplayName = "Thickness")) float Thickness,
		UPARAM(meta = (DisplayName = "Wall Height")) float WallHeight,
		UPARAM(meta = (DisplayName = "Extruded")) bool bExtruded,
		UPARAM(meta = (DisplayName = "Extrusion Height")) float ExtrusionHeight,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	// Surface shape nodes for point cloud tessellation
	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Surface Node", meta = (Keywords = "Create, Shape, Node, Surface, Tessellation, Point Cloud"))
	static FVoxelBooleanTreeNode MakeSurfaceNode(
		UPARAM(meta = (DisplayName = "Points")) const TArray<FVector>& Points,
		UPARAM(meta = (DisplayName = "Normals")) const TArray<FVector>& Normals,
		UPARAM(meta = (DisplayName = "Tessellation Radius")) float TessellationRadius,
		UPARAM(meta = (DisplayName = "Thickness")) float Thickness,
		UPARAM(meta = (DisplayName = "Use Delaunay")) bool bUseDelaunay,
		UPARAM(meta = (DisplayName = "Close Surface")) bool bCloseSurface,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Atlas Surface Node", meta = (Keywords = "Create, Shape, Node, Surface, Atlas, UV"))
	static FVoxelBooleanTreeNode MakeAtlasSurfaceNode(
		UPARAM(meta = (DisplayName = "Points")) const TArray<FVector>& Points,
		UPARAM(meta = (DisplayName = "Normals")) const TArray<FVector>& Normals,
		UPARAM(meta = (DisplayName = "UVs")) const TArray<FVector2D>& UVs,
		UPARAM(meta = (DisplayName = "Atlas IDs")) const TArray<int32>& AtlasIDs,
		UPARAM(meta = (DisplayName = "Tessellation Radius")) float TessellationRadius,
		UPARAM(meta = (DisplayName = "Thickness")) float Thickness,
		UPARAM(meta = (DisplayName = "Use Advanced Tessellation")) bool bUseAdvancedTessellation,
		UPARAM(meta = (DisplayName = "Generate LODs")) bool bGenerateLODs,
		UPARAM(meta = (DisplayName = "LOD Levels")) int32 LODLevels,
		UPARAM(meta = (DisplayName = "LOD Reduction Factor")) float LODReductionFactor,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Dynamic Surface Node", meta = (Keywords = "Create, Shape, Node, Surface, Dynamic, Adaptive"))
	static FVoxelBooleanTreeNode MakeDynamicSurfaceNode(
		UPARAM(meta = (DisplayName = "Points")) const TArray<FVector>& Points,
		UPARAM(meta = (DisplayName = "Normals")) const TArray<FVector>& Normals,
		UPARAM(meta = (DisplayName = "Weights")) const TArray<float>& Weights,
		UPARAM(meta = (DisplayName = "Algorithm")) const FString& Algorithm,
		UPARAM(meta = (DisplayName = "Thickness")) float Thickness,
		UPARAM(meta = (DisplayName = "Adaptive")) bool bAdaptive,
		UPARAM(meta = (DisplayName = "Min Confidence")) float MinConfidence,
		UPARAM(meta = (DisplayName = "Smoothing Iterations")) int32 SmoothingIterations,
		UPARAM(meta = (DisplayName = "Fill Holes")) bool bFillHoles,
		UPARAM(meta = (DisplayName = "Max Hole Size")) float MaxHoleSize,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Custom Shape Node", meta = (Keywords = "Create, Shape, Node"))
	static FVoxelBooleanTreeNode MakeCustomShapeNode(
		UPARAM(meta = (DisplayName = "Shape", BaseStruct = "/Script/Voxel.VoxelShape")) const FVoxelInstancedStruct& Shape,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Label Node", meta = (Keywords = "Create, Shape, Node, Text, Label, Font, Letter"))
	static FVoxelBooleanTreeNode MakeLabelNode(
		UPARAM(meta = (DisplayName = "Character")) const FString& Character,
		UPARAM(meta = (DisplayName = "Line Width")) float LineWidth,
		UPARAM(meta = (DisplayName = "Scale")) const FVector& Scale3D,
		UPARAM(meta = (DisplayName = "Direction (Unit)")) const FVector& Direction,
		UPARAM(meta = (DisplayName = "Use 5x7 Font")) bool bUse5x7,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);
	
	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Boundary Wall Node", meta = (Keywords = "Create, Shape, Node, Wall, Boundary, Intersection"))
	static FVoxelBooleanTreeNode MakeBoundaryWallNode(
		UPARAM(meta = (DisplayName = "Base Roads")) const TArray<FVoxelBooleanTreeNode>& RoadNodes,
		UPARAM(meta = (DisplayName = "Wall Height")) float WallHeight,
		UPARAM(meta = (DisplayName = "Wall Thickness")) float WallThickness,
		UPARAM(meta = (DisplayName = "Exclusion Points")) const TArray<FVector>& ExclusionPoints,
		UPARAM(meta = (DisplayName = "Exclusion Radius")) float ExclusionRadius,
		UPARAM(meta = (DisplayName = "Generate Inner Boundaries")) bool bGenerateInnerBoundaries,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Road With Walls Node", meta = (Keywords = "Create, Shape, Node, Road, Street, Walls, Safety, Parametric"))
	static FVoxelBooleanTreeNode MakeRoadWithWallsNode(
		UPARAM(meta = (DisplayName = "Start Point")) const FVector& StartPoint,
		UPARAM(meta = (DisplayName = "End Point")) const FVector& EndPoint,
		UPARAM(meta = (DisplayName = "Road Width")) float RoadWidth,
		UPARAM(meta = (DisplayName = "Road Thickness")) float RoadThickness,
		UPARAM(meta = (DisplayName = "Vertical Curvature")) float VerticalCurvature,
		UPARAM(meta = (DisplayName = "Horizontal Curvature")) float HorizontalCurvature,
		UPARAM(meta = (DisplayName = "Twist Angle")) float TwistAngle,
		UPARAM(meta = (DisplayName = "Include Walls")) bool bIncludeWalls,
		UPARAM(meta = (DisplayName = "Wall Height")) float WallHeight,
		UPARAM(meta = (DisplayName = "Wall Thickness")) float WallThickness,
		UPARAM(meta = (DisplayName = "Wall Start Offset")) float WallStartOffset,
		UPARAM(meta = (DisplayName = "Wall End Offset")) float WallEndOffset,
		UPARAM(meta = (DisplayName = "Wall Side Mode")) int32 WallSideMode,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Road Network Node", meta = (Keywords = "Create, Shape, Node, Road, Network, Intersection, Union, Walls, Pipe"))
	static FVoxelBooleanTreeNode MakeRoadNetworkNode(
		UPARAM(meta = (DisplayName = "Road Segments")) const TArray<FVoxelRoadSegment>& RoadSegments,
		UPARAM(meta = (DisplayName = "Include Walls")) bool bIncludeWalls,
		UPARAM(meta = (DisplayName = "Wall Height")) float WallHeight,
		UPARAM(meta = (DisplayName = "Wall Thickness")) float WallThickness,
		UPARAM(meta = (DisplayName = "Union Smoothness")) float UnionSmoothness,
		UPARAM(meta = (DisplayName = "Debug Mode")) bool bDebugMode,
		UPARAM(meta = (DisplayName = "Surface Roads")) bool bSurfaceRoads,
		UPARAM(meta = (DisplayName = "Surface Wall Offset")) float SurfaceWallOffset,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	// === Make Operation Node ===
	
	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Boolean Tree Node", meta = (Keywords = "Create, Tree, Node, Operation, Children"))
	static FVoxelBooleanTreeNode MakeBooleanTreeNode(
		UPARAM(meta = (DisplayName = "Children")) const TArray<FVoxelBooleanTreeNode>& Children,
		UPARAM(meta = (DisplayName = "Operation")) EVoxelBooleanOperation Operation,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	// === Make Boolean Tree Stamp ===
	
	UFUNCTION(BlueprintCallable, Category = "Voxel|Boolean Tree", DisplayName = "Make Boolean Tree Stamp", meta = (Keywords = "Construct, Create", Operation = "Union", OperationSmoothness = "10.0", Layer = "/Voxel/Default/DefaultVolumeLayer.DefaultVolumeLayer", BlendMode = "Additive", Transform = "0.000000,0.000000,0.000000|0.000000,0.000000,-0.000000|1.000000,1.000000,1.000000", Behavior = "AffectAll", Priority = "0", Smoothness = "100.000000", MetadataOverrides = "(Overrides=)", LODRange = "(Min=0,Max=32)", bDisableStampSelection = "false", bApplyOnVoid = "true", BoundsExtension = "1.000000", AutoCreateRefTerm = "AdditionalLayers,Children"))
	static void MakeBooleanTreeStamp(
		FVoxelShapeStampRef& Stamp,
		UPARAM(meta = (DisplayName = "Children", ToolTip = "Child nodes to combine with the operation")) const TArray<FVoxelBooleanTreeNode>& Children,
		UPARAM(meta = (DisplayName = "Operation", ToolTip = "Boolean operation to apply to children")) EVoxelBooleanOperation Operation,
		UPARAM(meta = (DisplayName = "Operation Smoothness", ToolTip = "Smoothness of the boolean operation")) float OperationSmoothness,
		UPARAM(meta = (DisplayName = "Surface Type", ToolTip = "")) UVoxelSurfaceTypeInterface* SurfaceType,
		UPARAM(meta = (DisplayName = "Layer", ToolTip = "Layer that this stamps belong to")) UVoxelVolumeLayer* Layer,
		UPARAM(meta = (DisplayName = "Blend Mode", ToolTip = "")) EVoxelVolumeBlendMode BlendMode,
		UPARAM(meta = (DisplayName = "Additional Layers", ToolTip = "")) TArray<UVoxelVolumeLayer*> AdditionalLayers,
		UPARAM(meta = (DisplayName = "Transform", ToolTip = "")) FTransform Transform,
		UPARAM(meta = (DisplayName = "Behavior", ToolTip = "")) EVoxelStampBehavior Behavior,
		UPARAM(meta = (DisplayName = "Priority", ToolTip = "Priority of the stamp within its layer")) int32 Priority,
		UPARAM(meta = (DisplayName = "Smoothness", ToolTip = "")) float Smoothness,
		UPARAM(meta = (DisplayName = "Metadata Overrides", ToolTip = "")) FVoxelMetadataOverrides MetadataOverrides,
		UPARAM(meta = (DisplayName = "LOD Range", ToolTip = "This stamp will only be applied on LODs within this range (inclusive)")) FInt32Interval LODRange,
		UPARAM(meta = (DisplayName = "Disable Stamp Selection", ToolTip = "If true you won't be able to select this stamp by clicking on it")) bool bDisableStampSelection,
		UPARAM(meta = (DisplayName = "Apply on Void", ToolTip = "If false, this stamp will only apply on parts where another stamp has been applied first")) bool bApplyOnVoid,
		UPARAM(meta = (DisplayName = "Bounds Extension", ToolTip = "By how much to extend the bounds, relative to the bounds size")) float BoundsExtension);

	// === Simplified Boolean Operations ===
	
	UFUNCTION(BlueprintCallable, Category = "Voxel|Boolean Tree", DisplayName = "Union Shapes", meta = (Keywords = "Combine, Add", Smoothness = "10.0", Transform = "0.000000,0.000000,0.000000|0.000000,0.000000,-0.000000|1.000000,1.000000,1.000000"))
	static void UnionShapes(
		FVoxelShapeStampRef& Stamp,
		UPARAM(meta = (DisplayName = "Shapes", ToolTip = "Shapes to union together")) const TArray<FVoxelBooleanTreeNode>& Shapes,
		UPARAM(meta = (DisplayName = "Smoothness", ToolTip = "Smoothness of the union operation")) float Smoothness,
		UPARAM(meta = (DisplayName = "Transform", ToolTip = "Transform to apply to the result")) FTransform Transform);

	UFUNCTION(BlueprintCallable, Category = "Voxel|Boolean Tree", DisplayName = "Subtract Shapes", meta = (Keywords = "Difference, Cut", Smoothness = "10.0", Transform = "0.000000,0.000000,0.000000|0.000000,0.000000,-0.000000|1.000000,1.000000,1.000000"))
	static void SubtractShapes(
		FVoxelShapeStampRef& Stamp,
		UPARAM(meta = (DisplayName = "Base Shape", ToolTip = "Base shape to subtract from")) const FVoxelBooleanTreeNode& BaseShape,
		UPARAM(meta = (DisplayName = "Shapes to Subtract", ToolTip = "Shapes to subtract from the base")) const TArray<FVoxelBooleanTreeNode>& ShapesToSubtract,
		UPARAM(meta = (DisplayName = "Smoothness", ToolTip = "Smoothness of the subtract operation")) float Smoothness,
		UPARAM(meta = (DisplayName = "Transform", ToolTip = "Transform to apply to the result")) FTransform Transform);

	UFUNCTION(BlueprintCallable, Category = "Voxel|Boolean Tree", DisplayName = "Intersect Shapes", meta = (Keywords = "Common, Overlap", Smoothness = "10.0", Transform = "0.000000,0.000000,0.000000|0.000000,0.000000,-0.000000|1.000000,1.000000,1.000000"))
	static void IntersectShapes(
		FVoxelShapeStampRef& Stamp,
		UPARAM(meta = (DisplayName = "Shapes", ToolTip = "Shapes to intersect")) const TArray<FVoxelBooleanTreeNode>& Shapes,
		UPARAM(meta = (DisplayName = "Smoothness", ToolTip = "Smoothness of the intersect operation")) float Smoothness,
		UPARAM(meta = (DisplayName = "Transform", ToolTip = "Transform to apply to the result")) FTransform Transform);

	// === Utility Functions ===

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Transform Node", meta = (Keywords = "Modify"))
	static FVoxelBooleanTreeNode TransformNode(
		UPARAM(meta = (DisplayName = "Node")) const FVoxelBooleanTreeNode& Node,
		UPARAM(meta = (DisplayName = "New Transform")) const FTransform& NewTransform);

	// === Children Management Functions ===

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Get Node Children", meta = (Keywords = "Access, Children"))
	static TArray<FVoxelBooleanTreeNode> GetNodeChildren(
		UPARAM(meta = (DisplayName = "Node")) const FVoxelBooleanTreeNode& Node);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Set Node Children", meta = (Keywords = "Modify, Children"))
	static FVoxelBooleanTreeNode SetNodeChildren(
		UPARAM(meta = (DisplayName = "Node")) const FVoxelBooleanTreeNode& Node,
		UPARAM(meta = (DisplayName = "New Children")) const TArray<FVoxelBooleanTreeNode>& NewChildren);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Add Child to Node", meta = (Keywords = "Append, Children"))
	static FVoxelBooleanTreeNode AddChildToNode(
		UPARAM(meta = (DisplayName = "Node")) const FVoxelBooleanTreeNode& Node,
		UPARAM(meta = (DisplayName = "Child to Add")) const FVoxelBooleanTreeNode& ChildToAdd);

	// === XML Parsing Functions ===

	UFUNCTION(BlueprintCallable, Category = "Voxel|Boolean Tree", DisplayName = "Build Boolean Tree From XML", meta = (Keywords = "Parse, XML, String"))
	static FVoxelBooleanTreeNode BuildBooleanTreeFromXML(
		UPARAM(meta = (DisplayName = "XML String")) const FString& XMLString,
		UPARAM(meta = (DisplayName = "Error Message")) FString& OutErrorMessage);

	UFUNCTION(BlueprintCallable, Category = "Voxel|Boolean Tree", DisplayName = "Build Boolean Tree From XML File", meta = (Keywords = "Parse, XML, File"))
	static FVoxelBooleanTreeNode BuildBooleanTreeFromXMLFile(
		UPARAM(meta = (DisplayName = "File Path")) const FString& FilePath,
		UPARAM(meta = (DisplayName = "Error Message")) FString& OutErrorMessage);

	UFUNCTION(BlueprintCallable, Category = "Voxel|Boolean Tree", DisplayName = "Make Boolean Tree Stamp From XML", meta = (Keywords = "Parse, XML, Stamp"))
	static bool MakeBooleanTreeStampFromXML(
		UPARAM(meta = (DisplayName = "Stamp")) FVoxelShapeStampRef& Stamp,
		UPARAM(meta = (DisplayName = "XML String")) const FString& XMLString,
		UPARAM(meta = (DisplayName = "Surface Type", ToolTip = "Surface type for the stamp")) UVoxelSurfaceTypeInterface* SurfaceType,
		UPARAM(meta = (DisplayName = "Layer", ToolTip = "Layer for the stamp")) UVoxelVolumeLayer* Layer,
		UPARAM(meta = (DisplayName = "Default Transform")) const FTransform& DefaultTransform,
		UPARAM(meta = (DisplayName = "Error Message")) FString& OutErrorMessage);

	// Helper function to create stamp from a single node
	UFUNCTION(BlueprintCallable, Category = "Voxel|Boolean Tree", DisplayName = "Make Stamp From Node", meta = (Keywords = "Create, Stamp, Node"))
	static void MakeStampFromNode(
		FVoxelShapeStampRef& Stamp,
		UPARAM(meta = (DisplayName = "Node")) const FVoxelBooleanTreeNode& Node,
		UPARAM(meta = (DisplayName = "Surface Type", ToolTip = "")) UVoxelSurfaceTypeInterface* SurfaceType,
		UPARAM(meta = (DisplayName = "Layer", ToolTip = "Layer that this stamps belong to")) UVoxelVolumeLayer* Layer,
		UPARAM(meta = (DisplayName = "Transform", ToolTip = "")) FTransform Transform);

	// SetNodeSurfaceType removed - SurfaceType should be set at shape level

	// === Mesh Shape Functions ===

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Mesh Node", meta = (Keywords = "Create, Shape, Node, Mesh, Vertices, Triangles"))
	static FVoxelBooleanTreeNode MakeMeshNode(
		UPARAM(meta = (DisplayName = "Vertices")) const TArray<FVector>& Vertices,
		UPARAM(meta = (DisplayName = "Triangle Indices")) const TArray<int32>& TriangleIndices,
		UPARAM(meta = (DisplayName = "Shell Thickness")) float ShellThickness,
		UPARAM(meta = (DisplayName = "Solid Interior")) bool bSolidInterior,
		UPARAM(meta = (DisplayName = "Smoothing")) float Smoothing,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Cube Mesh Node", meta = (Keywords = "Create, Shape, Node, Cube, Mesh, Box"))
	static FVoxelBooleanTreeNode MakeCubeMeshNode(
		UPARAM(meta = (DisplayName = "Size")) const FVector& Size,
		UPARAM(meta = (DisplayName = "Shell Thickness")) float ShellThickness,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Sphere Mesh Node", meta = (Keywords = "Create, Shape, Node, Sphere, Mesh, Ball"))
	static FVoxelBooleanTreeNode MakeSphereMeshNode(
		UPARAM(meta = (DisplayName = "Radius")) float Radius,
		UPARAM(meta = (DisplayName = "Subdivisions")) int32 Subdivisions,
		UPARAM(meta = (DisplayName = "Shell Thickness")) float ShellThickness,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Cylinder Mesh Node", meta = (Keywords = "Create, Shape, Node, Cylinder, Mesh, Tube"))
	static FVoxelBooleanTreeNode MakeCylinderMeshNode(
		UPARAM(meta = (DisplayName = "Radius")) float Radius,
		UPARAM(meta = (DisplayName = "Height")) float Height,
		UPARAM(meta = (DisplayName = "Segments")) int32 Segments,
		UPARAM(meta = (DisplayName = "Shell Thickness")) float ShellThickness,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintPure, Category = "Voxel|Boolean Tree", DisplayName = "Make Plane Mesh Node", meta = (Keywords = "Create, Shape, Node, Plane, Mesh, Quad"))
	static FVoxelBooleanTreeNode MakePlaneMeshNode(
		UPARAM(meta = (DisplayName = "Size")) const FVector2D& Size,
		UPARAM(meta = (DisplayName = "Subdivisions")) int32 Subdivisions,
		UPARAM(meta = (DisplayName = "Shell Thickness")) float ShellThickness,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);

	UFUNCTION(BlueprintCallable, Category = "Voxel|Boolean Tree", DisplayName = "Import Mesh Node From Static Mesh", meta = (Keywords = "Import, Load, StaticMesh, Asset"))
	static FVoxelBooleanTreeNode ImportMeshNodeFromStaticMesh(
		UPARAM(meta = (DisplayName = "Static Mesh")) UStaticMesh* StaticMesh,
		UPARAM(meta = (DisplayName = "LOD Index")) int32 LODIndex,
		UPARAM(meta = (DisplayName = "Shell Thickness")) float ShellThickness,
		UPARAM(meta = (DisplayName = "Solid Interior")) bool bSolidInterior,
		UPARAM(meta = (DisplayName = "Transform")) const FTransform& Transform);
};
