import React from 'react';
import {AbsoluteFill, Composition, Img, registerRoot, staticFile, useCurrentFrame} from 'remotion';

function Walkthrough({names,captions}) {
  const frame = useCurrentFrame();
  const index = captions.findLastIndex(caption=>caption.startMs <= frame/24*1000);
  const caption = captions[index];
  return <AbsoluteFill style={{background:'#10251c',color:'#f2f6ed',fontFamily:'Segoe UI, sans-serif'}}>
    <div style={{height:42,display:'flex',alignItems:'center',padding:'0 32px',fontWeight:700,fontSize:19}}>
      NexusGraph · Recorded walkthrough
    </div>
    <Img src={staticFile(names[index]+'.png')} style={{width:1280,height:800,objectFit:'contain',alignSelf:'center'}}/>
    <div style={{position:'absolute',bottom:0,minHeight:58,left:0,right:0,padding:'12px 42px',
      background:'#10251c',fontWeight:650,fontSize:23,textAlign:'center',display:'grid',placeItems:'center'}}>
      {caption.text}
    </div>
  </AbsoluteFill>;
}
function Root() {
  return <Composition id="NexusGraph" component={Walkthrough} durationInFrames={2016} fps={24}
    width={1440} height={900} defaultProps={{names:['explorer'],
      captions:[{text:'NexusGraph',startMs:0,endMs:84000,timestampMs:0,confidence:null}],durations:[84]}}/>;
}
registerRoot(Root);
