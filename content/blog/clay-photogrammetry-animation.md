---
title: 'Clay, Photogrammetry & Animation'
date: '2025-05-07'
category: workshop
summary: A hands-on workshop exploring 3D scanning clay sculptures and bringing them to life through animation.
image: images/blog/clay-photogrammetry-animation.jpg
seo_title: 'Clay, Photogrammetry and Animation Workshop'
description: 'A hands-on workshop with Tom Ward: sculpt a clay character, scan it into 3D with Polycam photogrammetry, then animate it and place it in an immersive world.'
---

We invited Tom Ward into Play Office to take us through a process I really like: making something with our hands, bringing it into a computer and giving it a life of its own.

We started with clay. No need to know how to use 3D modelling software, just make a character! From there we explored how we could scan, animate and eventually place these characters in immersive environments.

## 1. Make and scan

We used [Polycam](https://poly.cam/tools/photogrammetry) to turn the clay characters into 3D models. Photogrammetry works by finding shared features across lots of photographs of an object. Try to keep the lighting even, move around the object and make sure your photographs overlap. Matt, textured surfaces tend to scan better than shiny ones.

## 2. Give it a skeleton

[Adobe Mixamo](https://www.mixamo.com/) lets you automatically rig suitable humanoid models and apply animations to them. Rigging is essentially giving a digital character a skeleton. We ran into problems here when our clay characters were not symmetrical, humanoid or sculpted in a T-pose or A-pose. Something worth knowing before you get too carried away making a creature with six legs! If you want to use Mixamo, start with a roughly symmetrical humanoid, with its arms held away from its body and its legs clearly separated. If you want to make something less human, you could look at [rigging it yourself in Blender](https://docs.blender.org/manual/en/latest/animation/armatures/index.html) instead.

[Adobe's guide to uploading and rigging characters](https://helpx.adobe.com/creative-cloud/help/mixamo-rigging-animation.html) is a useful starting point.

## 3. Put it somewhere

We then explored [STYLY](https://styly.cc/), a platform for putting together immersive scenes without having to build everything from scratch in a game engine. You may need to convert or tidy up your model along the way. [Blender](https://www.blender.org/) is a useful free tool for that.

There is something quite satisfying about seeing a little lump of clay become a character that moves. This is a nice way into several different technologies without needing to learn them all in depth at once. Thanks Tom!

## A few things that make a scan easier

Try putting the clay model somewhere you can photograph it from several heights. Avoid moving it between pictures unless your scanning tool supports that workflow. Pay particular attention to areas under the arms and around the legs, as these can be missed if all the photographs are taken from the same height. If you have a model with very little surface detail, adding texture may help the software identify corresponding points across photographs.

Before uploading to Mixamo, open the model in Blender and check for stray bits of the table or background. Keep a copy of the original scan. The [Blender mesh editing tools](https://docs.blender.org/manual/en/latest/modeling/meshes/index.html) can help you remove unwanted geometry. Make sure the model is upright and that the limbs are not fused together in the scan.

## What if your creature is not human?

This is where it gets interesting. Mixamo's automatic rigging is designed for humanoid characters, so rather than trying to force every sculpture into that system, you can choose a different way of animating it. A creature with many legs might need a custom armature in Blender. An object made of several rigid pieces could be animated by moving and rotating those pieces separately. A simple shape might only need a squash and stretch or a few carefully placed keyframes.

Try making the same character move in two different ways: once with a recognisable human movement and once with something completely unfamiliar. How does its personality change? The [Blender animation manual](https://docs.blender.org/manual/en/latest/animation/index.html) is a good resource for exploring these approaches. You do not need a complicated rig to make something feel alive.
