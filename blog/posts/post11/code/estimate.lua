-- Quarto runs this document filter from the post directory.
function Pandoc(doc)
  local python = os.getenv("BLOG11_PYTHON") or "python"
  if os.getenv("BLOG11_SNAPSHOT") ~= "1" then
    pandoc.pipe(python, {"code/model.py"}, "")
    pandoc.pipe(python, {"code/display.py"}, "")
  end
  local values = {}
  for line in io.lines("results/tables/values.txt") do
    local k,v = line:match("^([%w]+)=(.*)$")
    if k then values[k]=v end
  end
  local function replace(el)
    el.text = el.text:gsub("BVAL(%w-)END",function(k)
      return assert(values[k], "Missing model result "..k)
    end)
    return el
  end
  return doc:walk({Str=replace,RawBlock=replace})
end
