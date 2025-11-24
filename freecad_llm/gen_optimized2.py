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

base_shape = box.Shape
fillet_shape = base_shape.makeFillet(2, base_shape.Edges)
fillet_obj = doc.addObject("Part::Feature","Filleted")
fillet_obj.Shape = fillet_shape

doc.recompute()

cut_shape = fillet_obj.Shape.cut(cyl.Shape)
cut_obj = doc.addObject("Part::Feature","BoxWithHole")
cut_obj.Shape = cut_shape

doc.recompute()

doc.saveAs("C:/temp/llm_model_optimized.FCStd")

