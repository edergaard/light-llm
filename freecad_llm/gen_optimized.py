import FreeCAD as App
import Part

doc = App.newDocument("LLMModelOptimized")

box = doc.addObject("Part::Box","Box")
box.Length = 30
box.Width = 20
box.Height = 10

cyl = doc.addObject("Part::Cylinder","Hole")
cyl.Radius = 5
cyl.Height = 10
cyl.Placement.Base = App.Vector(15, 10, 0)

doc.recompute()

fillet = doc.addObject("Part::Fillet","Fillet")
fillet.Base = box
fillet.Edges = [f"Edge{i}" for i in range(1, len(box.Shape.Edges)+1)]
fillet.Radius = 2

doc.recompute()

cut = doc.addObject("Part::Cut","BoxWithHole")
cut.Base = fillet
cut.Tool = cyl

doc.recompute()

ch = doc.addObject("Part::Chamfer","Chamfer")
ch.Base = cut
ch.Edges = [f"Edge{i}" for i in range(1, len(cut.Shape.Edges)+1)]
ch.Size = 1

doc.recompute()

doc.saveAs("C:/temp/llm_model_optimized.FCStd")

