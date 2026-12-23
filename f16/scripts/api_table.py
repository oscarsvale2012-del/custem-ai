"""python api_table.py api.json     writes tests/roblox_api.lua: every Roblox class the cockpit uses with its real properties, methods and events (uses the script of the gun game)"""
import sys, os
H = os.path.dirname(os.path.abspath(__file__)); G = H + '/../../ar15-fps/scripts/'; s = open(G + 'api_table.py').read()
more = ' Weld Motor6D Seat ProximityPrompt SpecialMesh Accessory Decal Shirt Atmosphere Sky BloomEffect SunRaysEffect WedgePart Lighting StarterPlayer Model Humanoid Enum.MeshType Enum.HumanoidRigType Enum.HumanoidDisplayDistanceType Enum.ModelStreamingMode Enum.LightingStyle '
s = s.replace(' InsertService Folder', more + ' InsertService Folder').replace("open(H + '/place.py').read()", f"open(H + '/place.py').read() + open({G + 'place.py'!r}).read()"); sys.argv = ['', sys.argv[1], H + '/../tests/roblox_api.lua']; exec(compile(s, 'api_table', 'exec'), {'__file__': os.path.abspath(__file__), '__name__': '__main__'})
