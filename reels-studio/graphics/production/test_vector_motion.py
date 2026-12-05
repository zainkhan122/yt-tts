from PIL import Image
import pytest
from graphics.production.vector_motion import path_part,state,draw_shapes,MotionError

def test_path_reveals_by_distance():
    assert path_part([(0,0),(0,10),(10,10)],.75)==[(0,0),(0,10),(5,10)]
    assert path_part([(0,0),(0,10)],0)==[(0,0),(0,0)]

def test_word_timed_state_has_eased_motion_and_hold():
    n={'id':'x'};events=[{'node':'x','property':'offset','from':[0,10],'to':[0,0],'t0':1.,'t1':3.}]
    assert state(n,events,.5)['offset']==[0,10]
    assert state(n,events,2)['offset']==[0,5]
    assert state(n,events,4)['offset']==[0,0]

def test_real_path_render_reveals_instead_of_scaling():
    n={'id':'p','size':[100,20],'shapes':[{'kind':'path','points':[[0,10],[99,10]],'width':4,'fill':'#ffffff'}]}
    im=draw_shapes(n,.5)
    assert im.getpixel((30,20))[3]>0 and im.getpixel((170,20))[3]==0

def test_reject_clipped_text():
    n={'size':[40,40],'shapes':[{'kind':'text','text':'TOO LONG','size':22,'at':[0,0],'fill':'#ffffff'}]}
    with pytest.raises(MotionError,match='bounds'):draw_shapes(n)

def test_rect_reveal_masks_real_pixels():
    from graphics.production.vector_motion import prepare,render_frame
    s={'eyebrow':'TEST','title':'TEST','subtitle':'TEST','nodes':[{'id':'box','pos':[100,300],'size':[100,40],'shapes':[{'kind':'rect','box':[0,0,99,39],'fill':'#ff0000'}]}], 'compiled_events':[{'node':'box','property':'reveal','from':0,'to':1,'t0':0.,'t1':1.}]}
    prepare([s]);im=render_frame(s,.5)
    assert im.getpixel((180,620))[:3]==(255,0,0)
    assert im.getpixel((260,620))[:3]!=(255,0,0)

def test_word_caption_changes_at_real_cues():
    from graphics.production.vector_motion import caption_frame
    words=[{'text':'select','start':1.,'end':1.3},{'text':'cells','start':1.3,'end':1.7}]
    a=caption_frame(Image.new('RGB',(1080,1920)),words,1.1)
    b=caption_frame(Image.new('RGB',(1080,1920)),words,1.4)
    assert a.tobytes()!=b.tobytes()

def test_anchor_bound_connector_follows_moving_node_without_drift():
    from graphics.production.vector_motion import _anchor,state,_connector_points
    source={'id':'input','pos':[100,200],'size':[100,80],'anchors':{'out':[1,.5]}}
    target={'id':'output','pos':[400,200],'size':[120,100],'anchors':{'in':[0,.5]}}
    events=[{'node':'input','property':'offset','from':[0,0],'to':[50,0],'t0':0.,'t1':1.}]
    a=_anchor(source,'out',state(source,events,.25));b=_anchor(target,'in',state(target,events,.25))
    assert a==(157.8125,200.) and b==(340.,200.)
    pts=_connector_points(a,b,20)
    assert pts[0]==a and pts[-1]==b and len(pts)==33

def test_progress_shape_is_a_fill_not_a_moving_camera():
    node={'id':'meter','size':[100,20],'shapes':[{'kind':'progress','box':[0,0,100,20],'fill':'#00ff00','track':'#222222'}]}
    half=draw_shapes(node,.5);full=draw_shapes(node,1)
    assert half.getpixel((100,20))[1]>200
    assert full.getpixel((190,20))[1]>200
    assert half.getpixel((190,20))[1]<100

def test_workflow_contract_requires_input_process_output_and_timed_results():
    from graphics.production.vector_motion import validate_workflow,MotionError
    scene={'nodes':[{'id':'source'},{'id':'worker'},{'id':'result'}], 'events':[
      {'id':'arrive','t0':0.,'t1':.5},{'id':'work','t0':.6,'t1':1.3},{'id':'resolve','t0':1.4,'t1':2.}],
      'workflow':[
       {'id':'input','kind':'input','nodes':['source'],'events':['arrive'],'result':'A source artifact enters the scene'},
       {'id':'process','kind':'process','nodes':['worker'],'events':['work'],'result':'The central process visibly changes state'},
       {'id':'output','kind':'output','nodes':['result'],'events':['resolve'],'result':'A distinct finished result resolves clearly'}]}
    assert validate_workflow(scene)
    scene['workflow'][1]['events']=['arrive']
    with pytest.raises(MotionError,match='time-ordered'):validate_workflow(scene)

def test_generic_workflow_frame_is_deterministic_and_flow_is_bounded():
    from graphics.production.vector_motion import prepare,render_frame
    input_node={'id':'in','pos':[110,320],'size':[140,100],'z':1,'shapes':[{'kind':'rect','box':[0,0,140,100],'radius':14,'fill':'#3288cc'}],'anchors':{'out':[1,.5]}}
    output_node={'id':'out','pos':[390,320],'size':[150,110],'z':2,'shapes':[{'kind':'rect','box':[0,0,150,110],'radius':14,'fill':'#59c89c'}],'anchors':{'in':[0,.5]}}
    scene={'eyebrow':'PROCESS','title':'Input to output','subtitle':'Illustrative workflow','nodes':[input_node,output_node],'connectors':[{'id':'io','from':{'node':'in','anchor':'out'},'to':{'node':'out','anchor':'in'},'color':'#f3ba55','width':5,'bend':22,'flow':True,'speed':.7}],'compiled_events':[]}
    prepare([scene]);a=render_frame(scene,.25);b=render_frame(scene,.25);c=render_frame(scene,.75)
    assert a.tobytes()==b.tobytes() and a.tobytes()!=c.tobytes()
