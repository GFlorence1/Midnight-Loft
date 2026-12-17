import bpy
D=bpy.data
def optics(s):
    tr=D.node_groups.new('B13 | '+s.name[:2]+' night stock','CompositorNodeTree')
    tr.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    s.compositing_node_group=tr;s.render.use_compositing=True
    def effect(name,x,y=0):
        a=tr.nodes.new(name);a.location=(x,y);return a
    def wire(a,b):tr.links.new(a,b)
    layer=effect('CompositorNodeRLayers',-1116);layer.scene=s
    bloom=effect('CompositorNodeGlare',-873)
    for p,v in [('Type','Fog Glow'),('Quality','High'),('Threshold',.635),('Size',.599),('Smoothness',.227),('Saturation',.839),('Strength',.424)]:bloom.inputs[p].default_value=v
    wire(layer.outputs[0],bloom.inputs[0])
    sat=effect('CompositorNodeHueSat',-642);sat.inputs['Saturation'].default_value=.93
    wire(bloom.outputs[0],sat.inputs['Image'])
    a=effect('ShaderNodeMix',-414);a.data_type='RGBA';a.blend_type='ADD';a.inputs[0].default_value=1
    a.inputs[7].default_value=(.00138,.00238,.00385,1);wire(sat.outputs['Image'],a.inputs[6])
    g=effect('ShaderNodeMix',-203);g.data_type='RGBA';g.blend_type='MULTIPLY';g.inputs[0].default_value=1.
    g.inputs[7].default_value=(1.068,1.011,1.004,1);wire(a.outputs[2],g.inputs[6])
    mask=effect('CompositorNodeEllipseMask',-610,-451);mask.inputs['Size'].default_value=(.941,.852)
    blur=effect('CompositorNodeBlur',-397,-451)
    blur.inputs['Size'].default_value=(294,245);wire(mask.outputs[0],blur.inputs[0])
    remap=effect('ShaderNodeMath',-194,-451);remap.operation='MULTIPLY_ADD'
    remap.inputs[1].default_value=.242;remap.inputs[2].default_value=.806;wire(blur.outputs[0],remap.inputs[0])
    v=effect('ShaderNodeMix',42);v.data_type='RGBA';v.blend_type='MULTIPLY';v.inputs[0].default_value=1.
    wire(g.outputs[2],v.inputs[6]);wire(remap.outputs[0],v.inputs[7])
    out=effect('NodeGroupOutput',297);wire(v.outputs[2],out.inputs[0])
