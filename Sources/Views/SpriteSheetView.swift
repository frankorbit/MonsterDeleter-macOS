@preconcurrency import AppKit
import SwiftUI

struct SpriteSheetView: View {
  let animation: SpriteAnimation
  let displayHeight: CGFloat

  private let frames: [CGImage]

  init(
    animation: SpriteAnimation,
    displayHeight: CGFloat,
    frameProvider: SpriteSheetFrameProviding
  ) {
    self.animation = animation
    self.displayHeight = displayHeight
    frames = frameProvider.frames(for: animation.asset)
  }

  var body: some View {
    TimelineView(.animation(paused: animation.frameIndices.count <= 1)) { timeline in
      if let index = animation.frameIndex(at: timeline.date), frames.indices.contains(index) {
        Image(decorative: frames[index], scale: 1)
          .resizable()
          .interpolation(.high)
      } else {
        Color.clear
      }
    }
    .frame(width: frameSize.width, height: frameSize.height)
    .accessibilityHidden(true)
  }

  private var frameSize: CGSize {
    animation.asset.displaySize(height: displayHeight)
  }
}
