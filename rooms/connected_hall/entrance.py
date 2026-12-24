"""Generate entrance geometry in memory as the first stage of the combined hall."""
import bpy, math
from pathlib import Path
from mathutils import Vector
from blender_shared.door_assets import casing_margin
from blender_shared.shell import setup
from walls import REAR_THICKNESS, THICKNESS, wall


def build_entrance(geometry, ports):
    """Create the entrance and return its builder and final tread edges for the gallery."""
    ROOT = Path(__file__).resolve().parents[2]
    colors={'black':(0,0,0),'red':(168,0,0),'brown':(168,84,0),'yellow':(252,252,84),
    'cyan':(0,168,168),'aqua':(84,252,252),'gray':(168,168,168),'darkgray':(84,84,84),
    'white':(252,252,252),'pink':(252,84,252),'purple':(168,0,168),'green':(0,168,0),
    'lime':(84,252,84),'blue':(0,0,168),'salmon':(252,84,84)}
    scene,collections,geo=setup(colors)
    scene.cycles.samples=32
    scene.cycles.use_denoising=False
    scene.render.image_settings.color_mode='RGB'
    scene.render.fps=30
    for name in ['Staircase','Clock','Plants','Pixel_ornaments']:
     collection=bpy.data.collections.new(name)
     scene.collection.children.link(collection)
     collections[name]=collection
    put,box,mesh,beam,sphere,camera=geo.put,geo.box,geo.mesh,geo.beam,geo.sphere,geo.camera

    # Keep the original local axes on the pots and candle cups.
    def cyl(name,loc,radius,depth,mat,vertices=12):
     bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=depth,location=loc)
     return put(bpy.context.object,name,mat)

    atlas=bpy.data.images.load(str(ROOT/'source/room 010.png'));atlas.pack()
    atlasmat=bpy.data.materials.new('Original_room010_pixels_UNLIT');atlasmat.use_nodes=True
    n=atlasmat.node_tree.nodes;n.clear();tex=n.new('ShaderNodeTexImage');tex.image=atlas;tex.interpolation='Closest';tex.extension='EXTEND'
    e=n.new('ShaderNodeEmission');o=n.new('ShaderNodeOutputMaterial');atlasmat.node_tree.links.new(tex.outputs['Color'],e.inputs['Color']);atlasmat.node_tree.links.new(e.outputs[0],o.inputs['Surface'])
    # Put wall finishes on the inside of the openings. The gallery floor
    # closes the top of the rear wall, 18 cm below the upper walking level.
    half=geometry['gallery']['halfWidth']
    depth=ports['rear_left']['position'][1]
    wall(geo,'Back',2*half,(0,depth-REAR_THICKNESS),0,[ports['rear_left'],ports['rear_right']],
         height=geometry['stair']['rise']-.18,thickness=REAR_THICKNESS)
    for name,side,port in [('Left',-1,ports['entrance']),('Right',1,ports['right_side'])]:
     wall(geo,name,depth,(side*(half-THICKNESS),depth/2),-side*math.pi/2,[port],
          trim_gap=casing_margin(port['width']))
    wall(geo,'Front_inferred',2*half,(0,0),math.pi)
    for o in collections['Architecture'].objects:
     if o.name.startswith('Front_inferred'):o['inferred_surface']=True
    box('Red_floor',(0,depth/2,-.1),(2*half,depth+.2,.2),'red')

    geo.active='Staircase'
    # Export the actual tapered tread edges for the browser's floor and rail checks.
    stair=geometry['stair']
    N=stair['segments'];rise=stair['rise']/N
    centers=[]
    for i in range(N+1):
     t=i/N
     centers.append(Vector((stair['x']+stair['sweep']*math.sin(t*math.pi*stair['angle']),stair['y']+stair['length']*t,0)))
    widths=[stair['width']-stair['taper']*i/N for i in range(N+1)]
    left=[];right=[]
    for i,p in enumerate(centers):
     tangent=(centers[min(i+1,N)]-centers[max(i-1,0)]).normalized();across=Vector((tangent.y,-tangent.x,0))
     left.append(p-across*widths[i]/2);right.append(p+across*widths[i]/2)
    geometry['stairEdges']=[
     {'left':{'x':a.x,'y':a.y},'right':{'x':b.x,'y':b.y}}
     for a,b in zip(left,right)]
    for i in range(N):
     z=(i+1)*rise
     a,b,c,d=left[i],right[i],right[i+1],left[i+1]
     # Exposed top and riser only; the continuous side panels close the stair body.
     # Separate step sides used to overlap the curved panels, especially at the inside bend.
     verts=[(p.x,p.y,z) for p in [a,b,c,d]]+[(p.x,p.y,z-rise) for p in [a,b]]
     mesh(f'Step_{i+1:02}',verts,[(0,1,2,3),(4,5,1,0)],'brown')
     # Palette-defined riser shadow and thin gold tread edge.
     beam('Tread_ink',(a.x,a.y-.015,z+.012),(b.x,b.y-.015,z+.012),.047,'black')
     beam('Tread_gold',(a.x,a.y-.04,z+.033),(b.x,b.y-.04,z+.033),.022,'yellow')
     # Red runner across the middle, retaining brown edges.
     ac=a.lerp(b,.18);bc=a.lerp(b,.82);dc=d.lerp(c,.18);cc=d.lerp(c,.82)
     mesh('Red_carpet_tread',[(p.x,p.y,z+.01) for p in [ac,bc,cc,dc]],[(0,1,2,3)],'red')
     mesh('Red_carpet_riser',[(ac.x,ac.y-.005,z-rise),(bc.x,bc.y-.005,z-rise),(bc.x,bc.y-.005,z),(ac.x,ac.y-.005,z)],[(0,1,2,3)],'red')
    # Solid curved wooden side panels, as in the illustration; gold edges and dark outlines.
    for side_index,side in enumerate([left,right]):
     for i in range(N):
      a,b=side[i],side[i+1];z0=i*rise+.68;z1=(i+1)*rise+.68
      # Preserve the original lighting directions of the outward-facing body and inner panel.
      # They meet at the tread height instead of overlapping along a sloped lower edge.
      tread_z=(i+1)*rise
      body_face=(3,2,1,0) if side_index==0 else (0,1,2,3)
      mesh('Curved_stair_body',[(a.x,a.y,0),(b.x,b.y,0),(b.x,b.y,tread_z),(a.x,a.y,tread_z)],[body_face],'brown')
      mesh('Curved_wood_balustrade',[(a.x,a.y,tread_z),(b.x,b.y,tread_z),(b.x,b.y,z1),(a.x,a.y,z0)],[(0,1,2,3)],'brown')
      beam('Rail_ink',(a.x,a.y,z0),(b.x,b.y,z1),.10,'black')
      beam('Rail_gold',(a.x,a.y,z0+.04),(b.x,b.y,z1+.04),.06,'yellow')
    for p in [left[0],right[0]]:
     box('Newel_base',(p.x,p.y,.11),(.46,.46,.22),'black')
     box('Newel_gold_base',(p.x,p.y,.19),(.41,.41,.10),'yellow')
     box('Newel_wood',(p.x,p.y,.51),(.32,.32,.58),'brown')
     box('Newel_cap',(p.x,p.y,.82),(.48,.46,.12),'yellow')
     sphere('Newel_gargoyle_body',(p.x,p.y,.98),(.16,.13,.16),'brown')
     for dx in [-.13,0,.13]:
      bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.065,radius2=0,depth=.24,location=(p.x+dx,p.y,1.15));put(bpy.context.object,'Newel_gargoyle_crown','yellow')
     # Black pixel-like eyes on 3D finial.
     for dx in [-.055,.055]:box('Finial_eye',(p.x+dx,p.y-.126,1.02),(.035,.02,.035),'black')
    
    # Pixel UV surface helper. Uses the packed, unchanged original image as an atlas.
    def pixel_face(name,rect,x,y,z,w,h):
     u0,v0,u1,v1=rect
     obj=mesh(name,[(x-w/2,y,z),(x+w/2,y,z),(x+w/2,y,z+h),(x-w/2,y,z+h)],[(0,1,2,3)],atlasmat)
     uv=obj.data.uv_layers.new();coords=[(u0/640,1-v1/128),(u1/640,1-v1/128),(u1/640,1-v0/128),(u0/640,1-v0/128)]
     for i,loop in enumerate(uv.data):loop.uv=coords[i]
     return obj
    
    print('Staircase built',flush=True)
    geo.active='Clock'
    # Freestanding clock case, geometric side faces and original illustrated front.
    cx=-5.12;cy=5.96
    box('Clock_plinth',(cx,cy,.09),(.69,.40,.18),'black')
    box('Clock_foot_gold',(cx,cy-.01,.17),(.62,.40,.13),'yellow')
    box('Clock_case',(cx,cy,1.18),(.56,.35,2.05),'brown')
    box('Clock_case_ink',(cx,cy-.187,1.18),(.45,.02,1.96),'black')
    box('Clock_case_gold',(cx,cy-.206,1.18),(.37,.02,1.88),'yellow')
    box('Clock_case_red',(cx,cy-.22,1.18),(.30,.02,1.81),'red')
    box('Clock_pendulum_slot',(cx,cy-.236,1.09),(.20,.02,1.39),'black')
    beam('Clock_pendulum_rod',(cx,cy-.26,.49),(cx,cy-.26,1.60),.025,'yellow')
    sphere('Clock_pendulum',(cx,cy-.27,.46),(.075,.025,.09),'yellow')
    box('Clock_head',(cx,cy,2.32),(.70,.45,.67),'brown')
    box('Clock_head_ink',(cx,cy-.24,2.33),(.57,.02,.55),'black')
    sphere('Clock_face',(cx,cy-.27,2.34),(.235,.024,.235),'yellow')
    for i in range(12):
     t=i*math.tau/12
     box('Clock_hour',(cx+math.sin(t)*.175,cy-.303,2.34+math.cos(t)*.175),(.025,.014,.025),'black')
    beam('Clock_minute',(cx,cy-.32,2.34),(cx-.08,cy-.32,2.48),.027,'black')
    beam('Clock_hour_hand',(cx,cy-.325,2.34),(cx+.11,cy-.325,2.34),.03,'black')
    roof=[(cx-.40,cy-.25,2.66),(cx,cy-.25,2.98),(cx+.40,cy-.25,2.66)]
    mesh('Clock_pediment',roof,[(0,1,2)],'brown')
    for i in range(2):beam('Clock_pediment_trim',roof[i],roof[i+1],.045,'yellow')
    # Authentic pixel dial texture, kept as optional reference until its UV crop is verified.
    
    geo.active='Plants'
    def plant(planter):
     x,y=planter['x'],planter['y']
     cyl('Pot_foot',(x,y,.08),.24,.12,'purple')
     sphere('Purple_pot',(x,y,.37),(.40,.36,.38),'pink')
     cyl('Pot_rim',(x,y,.65),.30,.14,'purple')
     cyl('Pot_soil',(x,y,.726),.24,.01,'black')
     # A source-like belt around the pot.
     cyl('Pot_belt',(x,y,.34),.39,.06,'purple')
     for j in range(9):
      # Shorten only leaves facing the cellar door sweep or staircase.
      reach=planter.get('leafReach',{}).get(str(j),.52+(j%3)*.11)
      t=j*math.tau/9;top=1.15+(j%2)*.18
      start=Vector((x,y,.72));middle=Vector((x+math.cos(t)*reach*.5,y+math.sin(t)*reach*.5,top));end=Vector((x+math.cos(t)*reach,y+math.sin(t)*reach,top-.22))
      across=Vector((-math.sin(t),math.cos(t),0))*.10
      verts=[start,middle-across,end,middle+across,middle+Vector((0,0,.045))]
      obj=mesh('Angular_leaf',[tuple(v) for v in verts],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],'green')
      obj.data.materials.append(geo.mats['lime']);obj.data.polygons[2].material_index=1
    for planter in geometry['planters']:plant(planter)
    
    geo.active='Pixel_ornaments'
    # Build the plaster patch from colored runs of the source artwork.
    pixels=list(atlas.pixels[:]);aw,ah=atlas.size
    reverse={tuple(rgb):name for name,rgb in colors.items()}
    def getpixel(x,y):
     k=((ah-1-y)*aw+x)*4
     return tuple(round(pixels[k+i]*255) for i in range(3))
    def relief(name,rect,cx,y,z,pitch,allowed):
     u0,v0,u1,v1=rect
     for v in range(v0,v1):
      u=u0
      while u<u1:
       color=getpixel(u,v);end=u+1
       while end<u1 and getpixel(end,v)==color:end+=1
       if color in allowed:
        box(name,(cx+((u+end)/2-(u0+u1)/2)*pitch,y,z+(v1-v-.5)*pitch*1.2),((end-u)*pitch,.075,pitch*1.2),reverse[color])
       u=end
    # Use the final mounting heights underneath the gallery.
    for cx in [-4.62,-2.67,2.18,4.05]:
     sphere('Sconce_wall_plate',(cx,6.32,2.62),(.105,.045,.29),'darkgray')
     sphere('Sconce_silver_plate',(cx,6.285,2.62),(.085,.035,.25),'gray')
     sphere('Sconce_mask',(cx,6.21,2.66),(.105,.085,.125),'gray')
     for side in [-1,1]:
      sphere('Sconce_eye',(cx+side*.04,6.133,2.685),(.025,.014,.028),'black')
      points=[(cx,6.27,2.51),(cx+side*.15,6.24,2.59),(cx+side*.16,6.20,2.73),(cx+side*.11,6.18,2.785)]
      for start,end in zip(points,points[1:]):beam('Sconce_curved_arm',start,end,.035,'gray')
     beam('Sconce_drop',(cx,6.26,2.52),(cx,6.26,2.31),.037,'gray')
     sphere('Sconce_bottom_finial',(cx,6.26,2.32),(.04,.045,.065),'gray')
     beam('Sconce_projecting_bracket',(cx,6.28,2.60),(cx,6.04,2.60),.04,'gray')
     cyl('Sconce_candle_cup',(cx,6.04,2.765),.073,.045,'gray',16)
     beam('Sconce_cup_support',(cx,6.04,2.60),(cx,6.04,2.765),.028,'gray')
     cyl('Sconce_candle',(cx,6.04,2.845),.027,.13,'white',12)
     flame=sphere('Sconce_flame',(cx,6.04,2.95),(.026,.026,.055),'white')
     flame['bake_unlit']=True

    relief('Original_plaster_patch',(250,10,288,40),-1.65,6.28,2.20,.025,{(252,84,84),(168,0,0)})

    geo.active='Cameras'
    ref=camera('01_Reference',(0,-14,4.8),(0,4.6,1.65),lens=44)
    camera('02_Inside',(-4.9,.6,1.62),(.0,5.0,1.85),lens=20)
    camera('03_Reverse',(4.7,5.6,1.62),(-4.5,2.3,1.9),lens=20)
    camera('04_Stair_detail',(-3.6,1.9,1.62),(.2,4.8,1.9),lens=23)
    scene.camera=ref
    # Source image as a hidden reference object, packed into the blend.
    geo.active='Reference'
    refplane=pixel_face('Original_640x128_reference',(0,0,640,128),0,8,0,12.8,3.072)
    refplane.hide_render=True;refplane.hide_set(True)
    scene['style']='Source EGA palette, unlit, geometric reconstruction'
    # Open the file in a useful material preview camera view.
    for screen in bpy.data.screens:
     for area in screen.areas:
      if area.type=='VIEW_3D':
       area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.shading.type='MATERIAL'
    bpy.context.view_layer.update()
    return geo,left[-1],right[-1]
