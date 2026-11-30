import CoreGraphics
import Foundation
import Testing
@testable import MonsterDeleter

@MainActor
struct MonsterDeleterStoreTests {
  @Test
  func cancellationBeforeSwallowLeavesTargetAlone() async throws {
    let trash = RecordingTrashService()
    let store = makeStore(trash: trash)
    try await walkToConfirmation(store)

    store.confirmDestruction()
    #expect(store.phase == .eating)
    store.cancel()
    try await Task.sleep(for: .milliseconds(600))

    #expect(await trash.count == 0)
  }

  @Test
  func repeatedConfirmationTrashesOnceThenSquatsLaughsAndRunsLeft() async throws {
    let trash = RecordingTrashService()
    let store = makeStore(trash: trash)
    try await walkToConfirmation(store)
    let x = store.monsterPosition.x

    store.confirmDestruction()
    store.confirmDestruction()
    #expect(await trash.count == 0)

    let deadline = ContinuousClock.now + .seconds(6)
    while store.phase != .squatting && ContinuousClock.now < deadline {
      try await Task.sleep(for: .milliseconds(20))
    }
    try #require(store.phase == .squatting)
    let squat = try #require(store.monsterAnimation)
    #expect(squat.asset == .squat)
    #expect(squat.frameIndex(at: squat.startedAt.addingTimeInterval(MonsterDeleterStore.poopDropDelay)) == 5)
    #expect(squat.frameIndex(at: squat.startedAt.addingTimeInterval(MonsterDeleterStore.poopDropDelay + MonsterDeleterStore.poopFallDuration)) == 5)

    while store.phase != .laughing && ContinuousClock.now < deadline {
      try await Task.sleep(for: .milliseconds(20))
    }
    try #require(store.phase == .laughing)
    let laugh = try #require(store.monsterAnimation)
    #expect(laugh.asset == .laugh)
    #expect(laugh.frameIndices.count == 25)
    #expect(abs(laugh.duration - 2.25) < 0.001)
    #expect(store.monsterPosition.x == x)

    while store.phase != .runningAway && ContinuousClock.now < deadline {
      try await Task.sleep(for: .milliseconds(20))
    }
    #expect(store.phase == .runningAway)
    #expect(await trash.count == 1)
    try await Task.sleep(for: .milliseconds(60))
    #expect(store.monsterPosition.x < x)
    store.cancel()
  }

  private func makeStore(trash: RecordingTrashService) -> MonsterDeleterStore {
    MonsterDeleterStore(
      target: DestructionTarget(url: URL(fileURLWithPath: "/tmp/preview.txt"), displayName: "preview.txt"),
      trashService: trash,
      audioService: MonsterDeleterStoreAudioServiceSpy(),
      walkingDuration: 0,
      onFinished: {}
    )
  }

  private func walkToConfirmation(
    _ store: MonsterDeleterStore,
    targetPoint: CGPoint = CGPoint(x: 400, y: 300)
  ) async throws {
    store.lockTarget(at: targetPoint, canvasSize: CGSize(width: 1_200, height: 800))
    store.monsterDidAppear()
    let deadline = ContinuousClock.now + .seconds(2)
    while store.phase != .awaitingConfirmation && ContinuousClock.now < deadline {
      try await Task.sleep(for: .milliseconds(20))
    }
    try #require(store.phase == .awaitingConfirmation)
  }

  @Test
  func presentsLeftEdgeTargetOnTheRightOfTheMouth() async throws {
    let trash = RecordingTrashService()
    let store = makeStore(trash: trash)
    try await walkToConfirmation(store, targetPoint: CGPoint(x: 0, y: 300))

    #expect(store.swallowedFileOrigin.x > store.mouthPoint.x)
    #expect(store.swallowedFileOrigin.y == store.targetPoint.y)
    store.cancel()
  }

  @Test
  func reservesSpaceForConfirmationBelowAFrogNearTheBottom() {
    let store = makeStore(trash: RecordingTrashService())
    let canvas = CGSize(width: 1_200, height: 800)
    store.lockTarget(at: CGPoint(x: 400, y: 795), canvasSize: canvas)

    let confirmationBottom = store.monsterPosition.y + store.monsterSize.height
      + MonsterDeleterStore.confirmationGap + MonsterDeleterStore.confirmationHeight
    #expect(confirmationBottom <= canvas.height - MonsterDeleterStore.confirmationBottomInset)
    #expect(store.targetPoint.y == 795)
    store.cancel()
  }

  @Test
  func walksOnscreenAtApproximatelyConstantSpeed() async throws {
    let audioService = MonsterDeleterStoreAudioServiceSpy()
    let targetPoint = CGPoint(x: 400, y: 300)
    let canvasSize = CGSize(width: 1_200, height: 800)
    let store = MonsterDeleterStore(
      target: DestructionTarget(
        url: URL(fileURLWithPath: "/tmp/monster-target.txt"),
        displayName: "monster-target.txt"
      ),
      trashService: MonsterDeleterStoreTrashServiceStub(),
      audioService: audioService,
      walkingDuration: 0.2,
      onFinished: {}
    )

    store.lockTarget(at: targetPoint, canvasSize: canvasSize)

    #expect(store.phase == .walking)
    #expect(store.monsterPosition.x == -store.monsterSize.width)
    #expect(audioService.backgroundMusicPlayCount == 1)

    store.monsterDidAppear()

    let initialX = -store.monsterSize.width
    let destinationX = targetPoint.x - store.monsterSize.width - 30
    #expect(store.monsterPosition.x == initialX)

    try await Task.sleep(for: .milliseconds(100))

    let traveledFraction = (store.monsterPosition.x - initialX) / (destinationX - initialX)
    #expect(traveledFraction > 0.3)
    #expect(traveledFraction < 0.75)
    store.cancel()
  }
}

private actor RecordingTrashService: FileTrashServiceProtocol {
  private(set) var count = 0

  func trash(_ url: URL) async throws {
    count += 1
  }
}

private struct MonsterDeleterStoreTrashServiceStub: FileTrashServiceProtocol {
  func trash(_ url: URL) async throws {}
}

@MainActor
private final class MonsterDeleterStoreAudioServiceSpy: AudioServiceProtocol {
  private(set) var backgroundMusicPlayCount = 0

  func playBackgroundMusic() {
    backgroundMusicPlayCount += 1
  }

  func playVoice() {}
  func playExplosion() {}
  func stopAll() {}
}
