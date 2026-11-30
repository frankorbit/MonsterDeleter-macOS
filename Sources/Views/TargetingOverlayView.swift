import AppKit
import SwiftUI

struct TargetingOverlayView: View {
  @Bindable var store: MonsterDeleterStore

  private let frameProvider: SpriteSheetFrameProviding
  private let targetIcon: NSImage

  init(
    store: MonsterDeleterStore,
    frameProvider: SpriteSheetFrameProviding = SpriteSheetFrameCache()
  ) {
    self.store = store
    self.frameProvider = frameProvider
    self.targetIcon = NSWorkspace.shared.icon(forFile: store.target.url.path)
  }

  var body: some View {
    GeometryReader { proxy in
      ZStack(alignment: .topLeading) {
        Color.black.opacity(0.005)
          .allowsHitTesting(false)

        if store.phase == .targeting {
          targetingLayer(size: proxy.size)
            .transition(.opacity)
        }

        poopDropLayer
        monsterLayer
        swallowedFileLayer

        if store.showsConfirmation {
          confirmationLayer
        }

        if store.phase == .failed {
          failureLayer
        }
      }
      .frame(width: proxy.size.width, height: proxy.size.height)
    }
    .background(Color.clear)
    .task {
      await frameProvider.prepare([.lookAround, .idle, .eat, .squat, .laugh, .run])
    }
  }

  private func targetingLayer(size: CGSize) -> some View {
    ZStack {
      if let image = backgroundImage {
        Image(nsImage: image)
          .resizable()
          .scaledToFill()
          .opacity(0.34)
      } else {
        Color.black.opacity(0.48)
      }

      Color.black.opacity(0.22)

      VStack(spacing: 12) {
        Text("告诉奶蛙文件在哪里")
          .font(.system(size: 34, weight: .black, design: .rounded))
        Text(store.target.displayName)
          .font(.title3.weight(.semibold))
          .lineLimit(1)
          .padding(.horizontal, 18)
          .padding(.vertical, 9)
          .background(.ultraThinMaterial, in: Capsule())
        Text("点击文件图标所在位置 · Esc 取消")
          .foregroundStyle(.secondary)
      }
      .foregroundStyle(.white)
      .shadow(color: .black.opacity(0.65), radius: 10, y: 3)

      TargetingCursorView()
        .contentShape(Rectangle())
        .onTapGesture(coordinateSpace: .local) { point in
          store.lockTarget(at: point, canvasSize: size)
        }
    }
    .frame(width: size.width, height: size.height)
  }

  @ViewBuilder
  private var monsterLayer: some View {
    if let animation = store.monsterAnimation {
      SpriteSheetView(
        animation: animation,
        displayHeight: store.monsterSize.height,
        frameProvider: frameProvider
      )
        .frame(width: store.monsterSize.width, height: store.monsterSize.height)
        .position(
          x: store.monsterPosition.x + store.monsterSize.width / 2,
          y: store.monsterPosition.y + store.monsterSize.height / 2
        )
        .task {
          do {
            try await Task.sleep(for: .milliseconds(100))
          } catch {
            return
          }

          guard !Task.isCancelled else { return }
          store.monsterDidAppear()
        }
    }
  }

  @ViewBuilder
  private var swallowedFileLayer: some View {
    if store.phase == .eating, let animation = store.monsterAnimation {
      TimelineView(.animation) { timeline in
        let elapsed = timeline.date.timeIntervalSince(animation.startedAt)
        let travelDuration = MonsterDeleterStore.swallowDelay - MonsterDeleterStore.mouthOpensAfter
        let progress = min(1, max(0, (elapsed - MonsterDeleterStore.mouthOpensAfter) / travelDuration))
        let travel = progress * progress
        let origin = store.swallowedFileOrigin
        let mouth = store.mouthPoint

        Image(nsImage: targetIcon)
          .resizable()
          .scaledToFit()
          .frame(width: 54, height: 54)
          .scaleEffect(1 - travel * 0.94)
          .opacity(min(1, (1 - progress) * 8))
          .position(
            x: origin.x + (mouth.x - origin.x) * travel,
            y: origin.y + (mouth.y - origin.y) * travel
          )
      }
      .allowsHitTesting(false)
      .accessibilityHidden(true)
    }
  }

  @ViewBuilder
  private var poopDropLayer: some View {
    if store.phase == .squatting, let animation = store.monsterAnimation {
      TimelineView(.animation) { timeline in
        let elapsed = timeline.date.timeIntervalSince(animation.startedAt)
        let dropTime = elapsed - MonsterDeleterStore.poopDropDelay

        if dropTime >= 0 {
          let progress = min(dropTime / MonsterDeleterStore.poopFallDuration, 1)
          let fall = progress * progress
          let size = store.monsterSize
          let x = store.monsterPosition.x + size.width * (0.87 + 0.10 * progress)
          let y = store.monsterPosition.y + size.height * (0.77 + 0.16 * fall)

          Text("💩")
            .font(.system(size: 25))
            .scaleEffect(0.65 + 0.35 * progress)
            .opacity(min(1, max(0, (animation.duration - elapsed) / 0.15)))
            .position(x: x, y: y)
        }
      }
      .allowsHitTesting(false)
      .accessibilityHidden(true)
    }
  }

  private var confirmationLayer: some View {
    VStack(spacing: 14) {
      VStack(spacing: 4) {
        Text("奶蛙要吃掉这个目标吗？")
          .font(.system(size: 20, weight: .bold, design: .rounded))
        Text(store.target.displayName)
          .font(.system(size: 15, weight: .semibold))
          .lineLimit(1)
          .truncationMode(.middle)
      }
      .foregroundStyle(.black)
      .frame(maxWidth: 280)
      .padding(.horizontal, 16)
      .padding(.vertical, 12)
      .background(.white.opacity(0.95), in: RoundedRectangle(cornerRadius: 18, style: .continuous))
      .shadow(color: .black.opacity(0.25), radius: 14, y: 6)

      HStack(spacing: 12) {
        Button("算了") {
          store.cancel()
        }
        .keyboardShortcut(.cancelAction)

        Button("吃掉它") {
          store.confirmDestruction()
        }
        .buttonStyle(.borderedProminent)
        .tint(.blue)
        .keyboardShortcut(.defaultAction)
      }
      .controlSize(.large)
    }
    .frame(height: MonsterDeleterStore.confirmationHeight, alignment: .top)
    .position(
      x: confirmationX,
      y: store.monsterPosition.y + store.monsterSize.height
        + MonsterDeleterStore.confirmationGap + MonsterDeleterStore.confirmationHeight / 2
    )
  }

  private var failureLayer: some View {
    VStack(spacing: 16) {
      Image(systemName: "exclamationmark.triangle.fill")
        .font(.system(size: 34))
        .foregroundStyle(.yellow)
      Text("奶蛙没能把目标移入废纸篓")
        .font(.title2.bold())
      Text(store.errorMessage ?? "发生未知错误。")
        .foregroundStyle(.secondary)
        .multilineTextAlignment(.center)
        .frame(maxWidth: 360)
      Button("返回") {
        store.cancel()
      }
      .buttonStyle(.borderedProminent)
      .keyboardShortcut(.defaultAction)
    }
    .padding(28)
    .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 24, style: .continuous))
    .shadow(radius: 24)
    .frame(maxWidth: .infinity, maxHeight: .infinity)
  }

  private var confirmationX: CGFloat {
    let desired = store.monsterPosition.x + store.monsterSize.width / 2
    let inset = min(170, store.canvasSize.width / 2)
    return min(max(inset, desired), store.canvasSize.width - inset)
  }

  private var backgroundImage: NSImage? {
    let url = Bundle.main.url(forResource: "targeting-background", withExtension: "png", subdirectory: "Images")
      ?? Bundle.main.url(forResource: "targeting-background", withExtension: "png")
    return url.flatMap(NSImage.init(contentsOf:))
  }
}
