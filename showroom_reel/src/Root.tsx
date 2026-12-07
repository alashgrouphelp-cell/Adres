import React from 'react';
import {Composition} from 'remotion';
import {Reel} from './Reel';
import timeline from './timeline.json';

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Reel"
    component={Reel}
    width={1080}
    height={1920}
    fps={timeline.fps}
    durationInFrames={timeline.frames}
  />
);
