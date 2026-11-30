import CoreGraphics
import Foundation
import Observation
import SwiftUI

@Observable
@MainActor
final class MonsterDeleterStore {
  private(set) var phase: MonsterScenePhase = .targeting
  private(set) var targetPoint = CGPoint.zero
  private(set) var monsterPosition = CGPoint.zero
  private(set) var monsterAnimation: SpriteAnimation?
  private(set) var errorMessage: String?
  private(set) var canvasSize = CGSize.zero

  let target: DestructionTarget

  private let trashService: FileTrashServiceProtocol
  private let audioService: AudioServiceProtocol
  private let onFinished: @MainActor () -> Void
  private let walkingDuration: TimeInterval
  private let runningDuration: TimeInterval
  private var sequenceTask: Task<Void, Never>?
  private var isCommittingTrash = false
  private var hasFinished = false

  static let mouthOpensAfter: TimeInterval = 0.25
  static let swallowDelay: TimeInterval = 0.50
  static let poopDropDelay: TimeInterval = 0.75
  static let poopFallDuration: TimeInterval = 0.32
  static let confirmationHeight: CGFloat = 124
  static let confirmationGap: CGFloat = 10
  static let confirmationBottomInset: CGFloat = 16
  private let monsterHeight: CGFloat = 215
  private let mouthAnchor = CGPoint(x: 65.0 / 160, y: 35.0 / 208)

  init(
    target: DestructionTarget,
    trashService: FileTrashServiceProtocol = FileTrashService(),
    audioService: AudioServiceProtocol = AudioService(),
    walkingDuration: TimeInterval = 2.4,
    runningDuration: TimeInterval = 1.4,
    onFinished: @escaping @MainActor () -> Void
  ) {
    self.target = target
    self.trashService = trashService
    self.audioService = audioService
    self.walkingDuration = walkingDuration
    self.runningDuration = runningDuration
    self.onFinished = onFinished
  }

  var monsterSize: CGSize {
    SpriteSheetAsset.walk.displaySize(height: monsterHeight)
  }

  var showsConfirmation: Bool {
    phase == .awaitingConfirmation
  }

  var mouthPoint: CGPoint {
    CGPoint(
      x: monsterPosition.x + monsterSize.width * mouthAnchor.x,
      y: monsterPosition.y + monsterSize.height * mouthAnchor.y
    )
  }

  var swallowedFileOrigin: CGPoint {
    CGPoint(x: max(targetPoint.x, mouthPoint.x + 32), y: targetPoint.y)
  }

  func lockTarget(at point: CGPoint, canvasSize: CGSize) {
    guard phase == .targeting else { return }

    self.canvasSize = canvasSize
    targetPoint = point
    phase = .walking
    monsterAnimation = SpriteAnimation(asset: .walk, loops: true)

    let confirmationSpace = Self.confirmationGap + Self.confirmationHeight + Self.confirmationBottomInset
    let maximumY = max(0, canvasSize.height - monsterSize.height - confirmationSpace)
    let y = min(max(0, point.y - monsterSize.height * mouthAnchor.y), maximumY)
    monsterPosition = CGPoint(x: -monsterSize.width, y: y)
    audioService.playBackgroundMusic()
  }

  func monsterDidAppear() {
    guard phase == .walking, sequenceTask == nil else { return }

    let destinationX = max(8, targetPoint.x - monsterSize.width - 30)
    sequenceTask = Task { [weak self] in
      guard let self else { return }
      guard await walkMonster(to: destinationX) else { return }
      monsterAnimation = SpriteAnimation(asset: .lookAround, loops: false)
      phase = .awaitingConfirmation
    }
  }

  func confirmDestruction() {
    guard phase == .awaitingConfirmation, !hasFinished else { return }

    let eating = SpriteAnimation(
      asset: .eat,
      frameIndices: [0, 1, 2, 2, 0, 0],
      framesPerSecond: 8,
      loops: false
    )
    monsterAnimation = eating
    phase = .eating
    sequenceTask = Task { [weak self] in
      guard let self, await pause(for: .seconds(Self.swallowDelay)) else { return }

      isCommittingTrash = true
      do {
        try await trashService.trash(target.url)
      } catch {
        isCommittingTrash = false
        audioService.stopAll()
        errorMessage = error.localizedDescription
        monsterAnimation = SpriteAnimation(asset: .idle, frameIndices: [0], loops: false)
        phase = .failed
        return
      }
      isCommittingTrash = false

      let timeLeft = max(0, eating.duration - Date.now.timeIntervalSince(eating.startedAt))
      guard await pause(for: .seconds(timeLeft)) else { return }
      await playExitSequence()
    }
  }

  func cancel() {
    guard !isCommittingTrash, !hasFinished else { return }
    sequenceTask?.cancel()
    finish()
  }

  private func playExitSequence() async {
    let squat = SpriteAnimation(
      asset: .squat,
      frameIndices: [0, 1, 2, 3, 4, 5, 5, 5, 5, 5, 6, 7],
      framesPerSecond: 8,
      loops: false
    )
    monsterAnimation = squat
    phase = .squatting
    guard await pause(for: .seconds(squat.duration)) else { return }

    // The source GIF displays each of its 25 frames for 90 ms.
    let laugh = SpriteAnimation(asset: .laugh, framesPerSecond: 1 / 0.09, loops: false)
    monsterAnimation = laugh
    phase = .laughing
    guard await pause(for: .seconds(laugh.duration)) else { return }
    await runAway()
  }

  private func runAway() async {
    phase = .runningAway
    monsterAnimation = SpriteAnimation(asset: .run, framesPerSecond: 10, loops: true)
    let destination = CGPoint(x: -monsterSize.width, y: monsterPosition.y)
    let duration = min(runningDuration, Double(abs(monsterPosition.x - destination.x)) / 650)
    guard await moveMonster(to: destination, duration: duration) else { return }
    finish()
  }

  private func finish() {
    guard !hasFinished else { return }
    hasFinished = true
    audioService.stopAll()
    onFinished()
  }

  private func walkMonster(to destinationX: CGFloat) async -> Bool {
    await moveMonster(
      to: CGPoint(x: destinationX, y: monsterPosition.y),
      duration: walkingDuration
    )
  }

  private func moveMonster(to destination: CGPoint, duration: TimeInterval) async -> Bool {
    let initialPosition = monsterPosition
    guard duration > 0 else {
      monsterPosition = destination
      return true
    }

    let startedAt = ProcessInfo.processInfo.systemUptime
    while !Task.isCancelled {
      let elapsed = ProcessInfo.processInfo.systemUptime - startedAt
      let progress = min(1, elapsed / duration)
      monsterPosition = CGPoint(
        x: initialPosition.x + (destination.x - initialPosition.x) * progress,
        y: initialPosition.y + (destination.y - initialPosition.y) * progress
      )

      if progress >= 1 {
        return true
      }

      guard await pause(for: .milliseconds(16)) else { return false }
    }

    return false
  }

  private func pause(for duration: Duration) async -> Bool {
    do {
      try await Task.sleep(for: duration)
      return !Task.isCancelled
    } catch {
      return false
    }
  }
}
