---
title: 'Touch Designer + Projection Mapping'
date: '2025-05-06'
category: workshop
summary: A sold-out workshop exploring audio-reactive visuals and projection mapping with TouchDesigner.
image: images/blog/touch-designer-projection-mapping.jpg
seo_title: 'TouchDesigner and Projection Mapping Workshop'
description: 'A sold-out TouchDesigner workshop at Play Office: audio-reactive visuals, node-based operators and projection mapping onto physical surfaces, for beginners.'
---

We had a full studio for our TouchDesigner workshop at Play Office, including three people who came over from the Isle of Wight.

I find [TouchDesigner](https://derivative.ca/) quite a difficult bit of software to introduce because it can do so many things. We focused on two things you can make with it: visuals that respond to sound, and projection mapping onto physical surfaces.

## Understanding operators

TouchDesigner is a node-based tool. Instead of writing everything as code, you connect little building blocks called operators. Three useful families to start with are:

- [TOPs](https://docs.derivative.ca/TOP): working with images and video.
- [CHOPs](https://docs.derivative.ca/CHOP): working with channels of data, including sound and movement.
- [SOPs](https://docs.derivative.ca/SOP): working with 3D geometry.

## Making visuals respond to sound

We explored the particlesGPU component, using audio to influence a particle system. If you are starting from scratch, try bringing audio in with an Audio Device In CHOP, extracting its level with an Analyze CHOP and using that value to control a visual parameter. The important thing is getting one thing to respond to another, before making the network more complicated.

## Projection mapping

We used [Kantan Mapper](https://docs.derivative.ca/Palette:kantanMapper), a tool for mapping images onto different shapes and surfaces. You can try this with a projector and a few cardboard boxes. Draw shapes that match the faces of the boxes and assign different visuals to them.

TouchDesigner has a [non-commercial licence](https://derivative.ca/download), with some limitations, and [Derivative's learning resources](https://learn.derivative.ca/) are a good place to continue. You do not need to understand every node before making something interesting.

## A small network to try yourself

Start with an [Audio Device In CHOP](https://docs.derivative.ca/Audio_Device_In_CHOP) and select your microphone or other input. Add an Analyze CHOP and set it to calculate RMS amplitude. Follow it with a Math CHOP to scale the values into a useful range and a Filter CHOP if you want to smooth sudden changes. Connect a Null CHOP at the end so you have a stable reference to your audio signal.

Try exporting its channel to the radius of a Circle TOP, or another parameter that gives you an obvious visual change. Adjust the scaling until quiet and loud sounds produce noticeably different results. Once that works, you can try using the same signal with particlesGPU. If you want different parts of an image to respond to different frequencies, explore the [Audio Spectrum CHOP](https://docs.derivative.ca/Audio_Spectrum_CHOP).

## Setting up a small projection mapping test

Before opening Kantan Mapper, position your projector and set its output resolution. Make a simple test image with a grid, and put a couple of boxes in the beam. Create a shape for each visible surface in Kantan Mapper and align the corners to the physical edges. Assign a different image or video to each shape, then try changing the content without moving the projector.

A mapping is specific to the position of the projector and the objects. If you move either, you will probably need to realign it. Black pixels do not remove the light already in a room, so ambient light and the colour of the projection surface make quite a difference. Start with one projector before adding multiple outputs. The [Kantan Mapper documentation](https://docs.derivative.ca/Palette:kantanMapper) and [TouchDesigner operator reference](https://docs.derivative.ca/Operator) are useful companions.

The suggested network above is a starting point for experimenting at home, not a recreation of the original workshop patch.
