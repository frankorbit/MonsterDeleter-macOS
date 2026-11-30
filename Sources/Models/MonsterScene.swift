import CoreGraphics
import Foundation

enum MonsterScenePhase: Equatable, Sendable {
  case targeting
  case walking
  case awaitingConfirmation
  case eating
  case squatting
  case laughing
  case runningAway
  case failed
}

struct SpriteSheetAsset: Equatable, Sendable {
  let resourceName: String
  let columns: Int
  let rows: Int
  let sourceFrameSize: CGSize

  func displaySize(height: CGFloat) -> CGSize {
    CGSize(width: height * sourceFrameSize.width / sourceFrameSize.height, height: height)
  }

  static let walk = naiwa("walk", frames: 8)
  static let idle = naiwa("idle", frames: 3)
  static let lookAround = naiwa("look-around", frames: 1)
  static let eat = naiwa("eat", frames: 5)
  static let squat = naiwa("squat", frames: 8)
  static let laugh = naiwa("laugh", columns: 5, rows: 5)
  static let run = naiwa("run", frames: 8)

  private static func naiwa(_ name: String, frames: Int) -> SpriteSheetAsset {
    naiwa(name, columns: frames, rows: 1)
  }

  private static func naiwa(_ name: String, columns: Int, rows: Int) -> SpriteSheetAsset {
    SpriteSheetAsset(
      resourceName: "naiwa-\(name)",
      columns: columns,
      rows: rows,
      sourceFrameSize: CGSize(width: 160, height: 208)
    )
  }
}

struct SpriteAnimation: Equatable, Sendable {
  let asset: SpriteSheetAsset
  let frameIndices: [Int]
  let framesPerSecond: Double
  let loops: Bool
  let startedAt: Date

  init(
    asset: SpriteSheetAsset,
    frameIndices: [Int]? = nil,
    framesPerSecond: Double = 8,
    loops: Bool,
    startedAt: Date = .now
  ) {
    self.asset = asset
    self.frameIndices = frameIndices ?? Array(0..<(asset.columns * asset.rows))
    self.framesPerSecond = framesPerSecond
    self.loops = loops
    self.startedAt = startedAt
  }

  func frameIndex(at date: Date) -> Int? {
    guard !frameIndices.isEmpty, framesPerSecond > 0 else { return nil }

    let elapsed = max(0, date.timeIntervalSince(startedAt))
    let playbackTime = loops ? elapsed.truncatingRemainder(dividingBy: duration) : min(elapsed, duration)
    let index = min(Int(playbackTime * framesPerSecond), frameIndices.count - 1)
    return frameIndices[index]
  }

  var duration: TimeInterval {
    guard framesPerSecond > 0 else { return 0 }
    return Double(frameIndices.count) / framesPerSecond
  }
}
