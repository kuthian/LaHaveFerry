import { Bone, BoneCard, SkeletonGroup } from "../Skeleton.tsx"

/** Placeholders for the notice editor, the visitors chart and the 511 check. */
export default function AdminSkeleton() {
  return (
    <SkeletonGroup label="Loading the admin page…">
      <BoneCard>
        <Bone className="h-5 w-20" />
        <Bone className="h-4 w-3/4" />
        <Bone className="h-20 w-full" />
        <Bone className="h-9 w-32" />
      </BoneCard>
      <BoneCard>
        <Bone className="h-5 w-20" />
        <Bone className="h-4 w-1/2" />
        <Bone className="h-32 w-full" />
      </BoneCard>
      <BoneCard>
        <Bone className="h-5 w-40" />
        <Bone className="h-4 w-2/3" />
        <Bone className="h-4 w-1/2" />
      </BoneCard>
    </SkeletonGroup>
  )
}
