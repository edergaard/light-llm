import FreeCAD as App
import Part

doc = App.newDocument("LLMModel")
box = doc.addObject("Part::Box","Box")
box.Length = 10
box.Width = 5
box.Height = 3
doc.recompute()
doc.saveAs("C:/temp/llm_model.FCStd")
