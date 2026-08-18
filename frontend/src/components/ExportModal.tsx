/** Terminal-styled export dialog for query results. */

import React from "react";
import { Button, Modal } from "antd";
import { CloseOutlined } from "@ant-design/icons";

const MONO_FONT =
  "'JetBrains Mono', 'Fira Code', 'Cascadia Code', Consolas, 'Courier New', monospace";

const COLORS = {
  bg: "#0D1117",
  headerBg: "#161B22",
  border: "#30363D",
  textDim: "#8B949E",
  textFaint: "#6E7681",
  textBright: "#E6EDF3",
  accent: "#16AA98",
};

interface ExportOption {
  value: "csv" | "json";
  glyph: string;
  label: string;
  desc: string;
}

const EXPORT_OPTIONS: ExportOption[] = [
  {
    value: "csv",
    glyph: "▦",
    label: "CSV 文件",
    desc: "rows → spreadsheet · Excel / WPS 可直接打开",
  },
  {
    value: "json",
    glyph: "{ }",
    label: "JSON 文件",
    desc: "rows → structured · 适合程序处理",
  },
];

interface ExportModalProps {
  open: boolean;
  onCancel: () => void;
  onConfirm: () => void;
  format: "csv" | "json";
  onFormatChange: (format: "csv" | "json") => void;
  rowCount: number;
  needsExecute: boolean;
  loading: boolean;
}

export const ExportModal: React.FC<ExportModalProps> = ({
  open,
  onCancel,
  onConfirm,
  format,
  onFormatChange,
  rowCount,
  needsExecute,
  loading,
}) => {
  return (
    <Modal
      open={open}
      onCancel={onCancel}
      width={520}
      closeIcon={<CloseOutlined style={{ color: COLORS.textDim }} />}
      title={
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 7,
            fontFamily: MONO_FONT,
            fontSize: 13,
            color: COLORS.textDim,
          }}
        >
          <span
            style={{
              width: 11,
              height: 11,
              borderRadius: "50%",
              background: "#FF5F56",
              display: "inline-block",
            }}
          />
          <span
            style={{
              width: 11,
              height: 11,
              borderRadius: "50%",
              background: "#FFBD2E",
              display: "inline-block",
            }}
          />
          <span
            style={{
              width: 11,
              height: 11,
              borderRadius: "50%",
              background: "#27C93F",
              display: "inline-block",
            }}
          />
          <span style={{ marginLeft: 8 }}>db-query — export</span>
        </div>
      }
      styles={{
        content: {
          background: COLORS.bg,
          border: `1px solid ${COLORS.border}`,
          borderRadius: 8,
          padding: 0,
          overflow: "hidden",
        },
        header: {
          background: COLORS.headerBg,
          borderBottom: `1px solid ${COLORS.border}`,
          margin: 0,
          padding: "10px 16px",
        },
        body: { padding: "20px 24px" },
        footer: {
          borderTop: `1px solid ${COLORS.border}`,
          padding: "12px 16px",
          margin: 0,
        },
      }}
      footer={
        <div
          style={{
            display: "flex",
            justifyContent: "flex-end",
            gap: 10,
            fontFamily: MONO_FONT,
          }}
        >
          <Button
            onClick={onCancel}
            style={{
              background: "transparent",
              borderColor: COLORS.border,
              color: COLORS.textDim,
              fontFamily: MONO_FONT,
            }}
          >
            ESC 取消
          </Button>
          <Button
            onClick={onConfirm}
            loading={loading}
            style={{
              background: COLORS.accent,
              borderColor: COLORS.accent,
              color: "#04120F",
              fontWeight: 700,
              fontFamily: MONO_FONT,
            }}
          >
            {needsExecute ? "⏎ 执行并导出" : "⏎ 导出"}
          </Button>
        </div>
      }
    >
      <div style={{ fontFamily: MONO_FONT, fontSize: 13, lineHeight: 1.8 }}>
        <div style={{ color: COLORS.textDim, marginBottom: 16 }}>
          <span style={{ color: COLORS.accent, fontWeight: 700 }}>$ </span>
          export --rows {needsExecute ? "?" : rowCount.toLocaleString()}
        </div>

        <div
          style={{ display: "flex", flexDirection: "column", gap: 10, marginBottom: 18 }}
        >
          {EXPORT_OPTIONS.map((opt) => {
            const active = format === opt.value;
            return (
              <div
                key={opt.value}
                role="button"
                aria-pressed={active}
                onClick={() => onFormatChange(opt.value)}
                style={{
                  cursor: "pointer",
                  display: "flex",
                  alignItems: "center",
                  gap: 12,
                  padding: "10px 14px",
                  border: `1px solid ${active ? COLORS.accent : COLORS.border}`,
                  background: active ? "rgba(22, 170, 152, 0.10)" : "transparent",
                  borderRadius: 4,
                }}
              >
                <span
                  style={{
                    color: active ? COLORS.accent : "transparent",
                    width: 12,
                    flexShrink: 0,
                    fontWeight: 700,
                  }}
                >
                  &gt;
                </span>
                <span
                  style={{
                    color: active ? COLORS.accent : COLORS.textDim,
                    width: 22,
                    flexShrink: 0,
                  }}
                >
                  {opt.glyph}
                </span>
                <span
                  style={{
                    color: active ? COLORS.textBright : COLORS.textDim,
                    fontWeight: active ? 700 : 400,
                    minWidth: 88,
                    flexShrink: 0,
                  }}
                >
                  {opt.label}
                </span>
                <span style={{ color: COLORS.textFaint, fontSize: 12 }}>
                  {opt.desc}
                </span>
              </div>
            );
          })}
        </div>

        <div style={{ color: COLORS.textFaint, fontSize: 12 }}>
          {needsExecute
            ? "# 没有可用结果,确认后将先执行查询再自动导出"
            : "# 将导出当前查询结果,格式以上方选择为准"}
        </div>
        <div style={{ color: COLORS.textFaint, fontSize: 12 }}>
          # 快捷键 Ctrl+Shift+E(Mac:⌘+Shift+E)可随时打开
        </div>
      </div>
    </Modal>
  );
};
