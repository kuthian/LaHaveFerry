import { Bone, BoneCard, SkeletonGroup } from "../Skeleton.tsx"

/** Placeholders shaped like the loaded page, so nothing jumps when it arrives. */
export default function HomeSkeleton() {
  return (
    <SkeletonGroup label="Loading the ferry status…">
      <div className="flex flex-col gap-2 rounded-2xl bg-slate-200/60 p-5">
        <Bone className="h-4 w-24" />
        <Bone className="h-9 w-48" />
        <Bone className="h-4 w-36" />
      </div>
      <BoneCard>
        <Bone className="h-5 w-24" />
        <Bone className="h-4 w-full" />
        <Bone className="h-4 w-1/2" />
        <Bone className="mt-1 h-10 w-36 rounded-xl" />
      </BoneCard>
      <div className="grid gap-3 sm:grid-cols-2">
        {["LaHave", "Riverport"].map((name) => (
          <BoneCard key={name} gap="gap-1">
            <Bone className="h-4 w-28" />
            <Bone className="h-9 w-32" />
            <Bone className="h-5 w-16" />
            <Bone className="h-3 w-40" />
          </BoneCard>
        ))}
      </div>
      <BoneCard>
        <Bone className="h-5 w-24" />
        <Bone className="h-4 w-full" />
        <Bone className="h-4 w-5/6" />
        <Bone className="h-4 w-2/3" />
      </BoneCard>
    </SkeletonGroup>
  )
}
