import type { Registration } from "./registrations.ts";
import type { SubmitResult } from "./reviews.ts";

/** 一份记录已经落盘（并且截图已处理）。登记版本才有 registration；手动选片没有。 */
export interface RecordPersisted {
  result: SubmitResult;
  registration: Registration | null;
}

/**
 * 接入点：记录落盘之后的后续步骤（#20 在这里接：把这一个记录文件单独做成 Git 提交并推送到
 * registration.repoPath，再到验收票 registration.ticket 下发评论）。
 * 本票什么都不做。手动选片（registration 为 null）永远不做 Git 提交，也不发评论。
 */
export async function afterRecordPersisted(_event: RecordPersisted): Promise<void> {}
