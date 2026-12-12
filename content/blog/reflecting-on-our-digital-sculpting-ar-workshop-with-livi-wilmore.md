---
title: 'Digital Sculpting & AR Workshop with Livi Wilmore'
date: '2025-02-18'
category: workshop
summary: Browser-based 3D modelling and augmented reality with artist Livi Wilmore.
image: images/blog/reflecting-on-our-digital-sculpting-ar-workshop-with-livi-wilmore.jpg
seo_title: 'Digital Sculpting and AR with Livi Wilmore'
description: 'Sculpting a digital croissant in the browser with SculptGL, then placing it in augmented reality: a free, beginner-friendly workshop with artist Livi Wilmore.'
---

Livi Wilmore joined us at Play Office to explore digital sculpting and augmented reality. Our starting point for making a 3D model? A croissant.

One of the things we wanted to explore was how much we could make using just a web browser, without needing to install a big piece of software or have access to a particularly powerful computer.

## Making a digital croissant

[SculptGL](https://stephaneginier.com/sculptgl/) is a browser-based sculpting tool. You can push, pull, smooth and paint a digital lump of material in much the same way you might work with clay. We had a go at getting the texture and colour of a croissant right, including its lovely golden-brown surface.

We then explored getting our models into AR using 8th Wall. The internet became a bit of a sticking point towards the end of the session. A useful reminder that browser-based tools remove some barriers, but can introduce others. If you are planning a workshop, it is worth having a local copy of your files and an offline alternative.

## Trying AR now

Since this workshop in February 2025, the original hosted 8th Wall platform has closed. The technology is now available through the [open-source 8th Wall project](https://8thwall.org/), with more information in [the announcement about the transition](https://info.nianticspatial.com/blog/8th-wall-open-source).

If you simply want to display a 3D model on a webpage and experiment with placing it in your surroundings, [model-viewer](https://modelviewer.dev/) is another useful starting point.

Livi also shared how AR can be used in heritage and storytelling. I particularly like the possibility of making something visible in a place where it no longer exists, or introducing a different story to a familiar space.

Thank you Livi, and everyone who came along to make croissants with us.

## A few things to know about making models for AR

A sculpt that looks good in a modelling tool might be quite demanding to display on a phone. Every little detail in the geometry adds to the amount of information the device needs to process. Try making a small model and exporting it before spending hours on a more complicated one. You can use Blender's [Decimate modifier](https://docs.blender.org/manual/en/latest/modeling/modifiers/generate/decimate.html) to experiment with reducing the number of faces. Save your original first.

For web-based work, GLB is often a useful format because geometry, materials and textures can travel together in a single file. [Khronos's introduction to glTF](https://www.khronos.org/gltf/) explains the format. The [model-viewer examples](https://modelviewer.dev/examples/augmentedreality/) show how you might display a model on a webpage and offer AR on compatible devices. Test on an actual phone, not just the computer you made it on.

## What does placing something in a space add?

Try making two versions of a small AR experiment: one where the object is simply displayed in 3D, and another where it is placed somewhere meaningful. A virtual object in an old shop window might tell a different story from the same object on a desk. If you are working with heritage, make it clear which parts of an experience are based on evidence and which are your own speculation.

Browser-based does not automatically mean accessible. Device compatibility, mobile data, permissions and the ability to hold and move a phone can all affect someone's experience. Having a non-AR way to explore the work is worth considering from the beginning.
